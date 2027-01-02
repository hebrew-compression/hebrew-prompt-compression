"""Generation loop: request chunks, validate replies, retry failures, and save progress.

Origin: original generate_batch.py lines 641-662 (RunConfig, RunSummary) and
lines 713-849 (generate_dataset).
Changes: moved verbatim (generate_dataset and its nested save() closure are kept
unchanged as requested; candidate to split into smaller helpers later). Only imports
and logging.getLogger("generate_batch") were added.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from batchgen.cases.normalize import normalize_case
from batchgen.cases.schedule import build_schedule, chunked, from_run_id, to_run_id
from batchgen.cases.text import word_count
from batchgen.cases.topics import TopicBank
from batchgen.cases.validation import check_case, check_uniqueness, ordered_case
from batchgen.llm.client import ChatClient
from batchgen.llm.prompt_builder import build_request, make_messages
from batchgen.llm.reply_parser import parse_cases
from batchgen.llm.token_budget import Budget, ContextBudgetError, TokenCounter
from batchgen.runner.progress import Progress
from batchgen.runner.storage import read_json, write_json_atomic

# Same logger name as before the split, so log filters set on "generate_batch" still apply.
log = logging.getLogger("generate_batch")


@dataclass
class RunConfig:
    """Settings for one generation run."""
    run: int
    chunk_size: int = 5
    per_domain: int | None = None  # cases per domain (None uses DOMAINS default of 16)
    max_attempts: int = 3
    strict_lengths: bool = False
    length_tolerance: float = 0.10
    limit: int | None = None  # generate only the first N cases (pilot)
    ids: Sequence[str] = ()  # generate only these prompt IDs, e.g. ("travel_01", "it_06")
    doc_boost: float = 1.3  # ask for this many times the table's doc length (see doc_request_target)
    budget: Budget = field(default_factory=Budget)
    meta: dict = field(default_factory=dict)  # written to report.json


@dataclass
class RunSummary:
    """Result of a run: how many cases were accepted, which failed, and why it stopped early."""
    accepted: int
    total: int
    failed_ids: list[str]
    stopped: str | None = None  # reason, if the run stopped early


def generate_dataset(
    llm: ChatClient,
    system_prompt: str,
    out_dir: Path,
    cfg: RunConfig,
    *,
    existing: Sequence[dict] = (),
    topics: TopicBank | None = None,
    count_tokens: TokenCounter | None = None,
) -> RunSummary:
    """Generate all cases of one run, chunk by chunk, checking, retrying and saving as it goes."""
    full_schedule = build_schedule(per_domain=cfg.per_domain, topics=topics, run=cfg.run)
    schedule = full_schedule
    if cfg.ids:
        wanted = set(cfg.ids)
        unknown = wanted - {s.id for s in full_schedule}
        if unknown:
            raise ValueError(f"unknown case IDs: {sorted(unknown)}")
        schedule = [s for s in full_schedule if s.id in wanted]
    if cfg.limit is not None:
        schedule = schedule[: cfg.limit]
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(exist_ok=True)
    batch_path, report_path = out_dir / "batch.json", out_dir / "report.json"

    # Resume: keep cases from an earlier run. Saved IDs carry the run number; map them back.
    accepted: dict[str, dict] = {}
    for saved in read_json(batch_path, []):
        case = dict(saved)
        case["id"] = from_run_id(case["id"])
        accepted[case["id"]] = case
    old_report = read_json(report_path, {})
    warnings: dict[str, list[str]] = {from_run_id(k): v for k, v in old_report.get("warnings", {}).items()}
    failed_ids: list[str] = []
    stopped: str | None = None

    def save() -> None:
        """Write batch.json and report.json for the current state (IDs with the run number)."""
        # Keep every accepted case (also ones outside this --ids/--limit selection), in dataset order.
        in_order = [accepted[s.id] for s in full_schedule if s.id in accepted]
        write_json_atomic(batch_path, [{**c, "id": to_run_id(c["id"], cfg.run)} for c in in_order])
        write_json_atomic(
            report_path,
            {
                "meta": cfg.meta,
                "complete": len(in_order) == len(full_schedule),
                "cases": len(in_order),
                "planned": len(full_schedule),
                "failed_ids": [to_run_id(i, cfg.run) for i in failed_ids],
                "stopped": stopped,
                "warnings": {to_run_id(k, cfg.run): v for k, v in warnings.items() if v},
            },
        )

    pending = [s for s in schedule if s.id not in accepted]
    if len(pending) < len(schedule):
        log.info("Resuming: %d of the selected cases already in %s", len(schedule) - len(pending), batch_path)
    progress = Progress(total=len(schedule), done=len(schedule) - len(pending))

    for chunk in chunked(pending, cfg.chunk_size):
        todo, feedback = chunk, []
        for attempt in range(1, cfg.max_attempts + 1):
            if not todo:
                break
            label = f"{todo[0].id}..{todo[-1].id} attempt {attempt}"

            earlier = [accepted[s.id] for s in full_schedule if s.id in accepted]
            request = build_request(todo, earlier, feedback, doc_boost=cfg.doc_boost)
            messages = make_messages(system_prompt, request)

            max_tokens: int | None = cfg.budget.max_tokens
            if count_tokens is not None:
                prompt_tokens = count_tokens(messages)
                try:
                    max_tokens = cfg.budget.answer_tokens(prompt_tokens, len(todo))
                except ContextBudgetError as err:
                    stopped = str(err)
                    log.error("Stopping before %s: %s", label, err)
                    save()
                    progress.close()
                    return RunSummary(len(accepted), len(schedule), failed_ids, stopped)
                log.info("Requesting %d cases: %s (prompt %d tokens, answer up to %d)",
                         len(todo), label, prompt_tokens, max_tokens)
            else:
                log.info("Requesting %d cases: %s", len(todo), label)

            reply = llm.complete(messages, max_tokens)
            reply_text = reply.text
            (raw_dir / f"{todo[0].id}_attempt{attempt}.txt").write_text(reply_text, encoding="utf-8")
            if reply.reasoning:
                (raw_dir / f"{todo[0].id}_attempt{attempt}_thinking.txt").write_text(reply.reasoning, encoding="utf-8")
                log.info("  thinking: %d words", word_count(reply.reasoning))
            if reply.finish_reason == "length":
                log.warning("  %s: the answer hit the token limit and was cut off", label)

            try:
                cases = parse_cases(reply_text)
            except ValueError as err:
                log.warning("  %s: %s", label, err)
                feedback = [f"your reply was not valid JSON ({err})"]
                log.info("    rejected the whole reply: not valid JSON")
                continue

            by_id = {c.get("id"): c for c in cases if isinstance(c, dict)}
            feedback, still_todo = [], []
            for slot in todo:
                case = by_id.get(slot.id)
                if case is None:
                    feedback.append(f"{slot.id}: missing from your reply")
                    still_todo.append(slot)
                    continue
                case, norm_notes = normalize_case(case)
                if norm_notes:
                    log.info("    %s: %s", slot.id, "; ".join(norm_notes))
                result = check_case(case, slot, strict_lengths=cfg.strict_lengths, tolerance=cfg.length_tolerance)
                if not result.errors:
                    result.errors += check_uniqueness(case, accepted, existing)
                if result.errors:
                    feedback += [f"{slot.id}: {e}" for e in result.errors]
                    still_todo.append(slot)
                else:
                    accepted[slot.id] = ordered_case(case)
                    warnings[slot.id] = result.warnings

            log.info("  accepted %d/%d", len(todo) - len(still_todo), len(todo))
            for msg in feedback:
                log.info("    rejected %s", msg)
            todo = still_todo
            save()

        if todo:
            ids = [s.id for s in todo]
            log.error("  gave up after %d attempts on %s", cfg.max_attempts, ids)
            failed_ids += ids
            save()
        progress.update(accepted=len(chunk) - len(todo), failed=len(todo))

    save()
    progress.close()
    return RunSummary(accepted=len(accepted), total=len(schedule), failed_ids=failed_ids)
