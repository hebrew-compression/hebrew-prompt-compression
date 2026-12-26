"""Teacher stage: compress the test cases with one teacher and save the results and a summary."""

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import replace
from statistics import mean
from typing import Any

from config import (
    BUDGET_CAPS,
    CACHE_DIR,
    DATA_DIR,
    DEFAULT_OUTPUT_TOKENS,
    FAKE,
    FAKE_DIR,
    LANGUAGES,
    SPEC_PATH,
    TRIAL_CASES,
    results_path,
)
from dotenv import load_dotenv
from providers import ChatCompletionsProvider
from teachers import TEACHERS, Teacher

from hebrew_token_tax.compressors import timed
from hebrew_token_tax.llm import FREE, FakeProvider, LLMClient, LLMRequest, guard_spend
from hebrew_token_tax.test3 import (
    TEACHER_MAX_ATTEMPTS,
    JsonStore,
    Method,
    Role,
    fake_reply,
    load_cases,
    load_prompts,
    record_key,
    resolve_roles,
    run_teachers,
    teacher_prompt_sha,
    teacher_request,
)

MS_PER_MINUTE = 60_000

RULE_ANCHOR = "Never delete numbers, dates, names, negations or conditions."

def with_extra_rule(prompts: dict[str, str], teacher: Teacher, language: str) -> dict[str, str]:
    """Creates a copy of the prompts dict with the teacher's extra rule after RULE_ANCHOR"""
    if not teacher.extra_rule:
        return prompts
    key = f"teacher_{language}"
    template = prompts[key]
    if template.count(RULE_ANCHOR) != 1:
        sys.exit("RULE_ANCHOR not found exactly once in the teacher prompt")
    return {**prompts, key: template.replace(RULE_ANCHOR, f"{RULE_ANCHOR}\n{teacher.extra_rule}")}

def parse_args() -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--teacher", choices=TEACHERS, required=True)
    parser.add_argument("--lang", choices=LANGUAGES, required=True)
    parser.add_argument("--limit", type=int, help="only the first N cases (default: all)")
    parser.add_argument("--fake", action="store_true", help="offline replies, separate cache")
    parser.add_argument("--confirm-spend", action="store_true", help="allow paid calls")
    return parser.parse_args()


def fake_teacher_reply(request: LLMRequest) -> str:
    """Test 3's offline teacher reply, which only recognises Test 3's teacher names."""
    return fake_reply(replace(request, role="teacher_sol"))


def build_client(teacher: Teacher, fake: bool) -> LLMClient:
    """The cached client for one teacher; fake replies go to their own cache."""
    if fake:
        return LLMClient(FAKE_DIR / "llm", {FAKE: FakeProvider(fake_teacher_reply)}, {})
    return LLMClient(
        CACHE_DIR / "llm",
        {teacher.provider: ChatCompletionsProvider(teacher)},
        {teacher.model: teacher.price},
        BUDGET_CAPS,
    )


def pending_jobs(
    cases: list[dict[str, Any]], method: Method, store: JsonStore, prompts: dict[str, str]
) -> list[tuple[dict[str, Any], Method]]:
    """Cases with no record, or a record made with different teacher prompts."""
    prompt_sha = teacher_prompt_sha(prompts, method.language)
    return [
        (case, method)
        for case in cases
        if (store.get(record_key(case, method)) or {}).get("prompt_sha") != prompt_sha
    ]


def check_spend(
    client: LLMClient,
    requests: Sequence[LLMRequest],
    trial_requests: Sequence[LLMRequest],
    args: argparse.Namespace,
) -> None:
    """Stop unless the spend is confirmed and a full run was preceded by the trial cases."""
    estimate = client.estimate(requests, DEFAULT_OUTPUT_TOKENS)
    worst_case = estimate.total * TEACHER_MAX_ATTEMPTS
    print(f"worst case, {TEACHER_MAX_ATTEMPTS} attempts for every case: ${worst_case:.3f}")
    guard_spend(client, estimate, args.confirm_spend, "teacher")
    if args.limit is None and not all(client.is_cached(request) for request in trial_requests):
        sys.exit(f"run --limit {TRIAL_CASES} first")


def summarize_run(
    client: LLMClient, records: list[dict[str, Any]], cases_run: int, minutes: float
) -> dict[str, Any]:
    """Quality, retry, time and token numbers of the stage."""
    # Failed cases are stored as actual_keep 1.0, which would distort the mean.
    keeps = [record["actual_keep"] for record in records if not record["teacher_failed"]]
    return {
        "cases": len(records),
        "failed": sum(record["teacher_failed"] for record in records),
        "length_misses": sum(record["length_miss"] for record in records),
        "mean_actual_keep": round(mean(keeps), 3) if keeps else None,
        "mean_attempts": round(mean(record["attempts"] for record in records), 2),
        "cases_run": cases_run,
        "new_calls": sum(client.ledger.new_by_stage.values()),
        "cached_calls": sum(client.ledger.cached_by_stage.values()),
        "minutes": round(minutes, 3),
        "minutes_per_case": round(minutes / cases_run, 3) if cases_run else None,
    }


def main() -> None:
    """Run the teacher stage for the teacher named on the command line."""
    args = parse_args()
    teacher = TEACHERS[args.teacher]
    if teacher.api_key_env and not args.fake:
        load_dotenv()
    prompts = load_prompts(SPEC_PATH)
    prompts = with_extra_rule(prompts, teacher, args.lang) 
    cases = load_cases(DATA_DIR, args.lang, args.limit)
    method = Method(args.lang, teacher.id, teacher.keep_rate)
    role = Role(teacher.provider, teacher.model, teacher.reasoning, teacher.max_output_tokens)
    roles = resolve_roles({teacher.id: role}, FAKE if args.fake else None, {FAKE: FAKE})
    client = build_client(teacher, args.fake)
    output_dir = results_path(args.lang, args.fake) / teacher.id
    store = JsonStore(output_dir / "compressions.json")
    jobs = pending_jobs(cases, method, store, prompts)

    if teacher.price != FREE and not args.fake:
        first_attempts = [teacher_request(roles, prompts, case, method, 0) for case, _ in jobs]
        trial = [teacher_request(roles, prompts, c, method, 0) for c in cases[:TRIAL_CASES]]
        check_spend(client, first_attempts, trial, args)

    _, elapsed_ms = timed(lambda: run_teachers(client, roles, prompts, jobs, store))
    records = [store.get(record_key(case, method)) for case in cases]
    summary = summarize_run(client, records, len(jobs), elapsed_ms / MS_PER_MINUTE)
    usage = [row for row in client.usage_by_role() if row["role"] == teacher.id]
    text = json.dumps({**summary, "usage": usage}, indent=2)
    print(text)
    # A rerun with nothing left to do must not replace the measured time with zero.
    if jobs:
        (output_dir / "compress_summary.json").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
