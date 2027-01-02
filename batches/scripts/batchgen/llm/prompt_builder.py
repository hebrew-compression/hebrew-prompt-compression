"""Prompt building: loading the system prompt and assembling compact per-chunk user requests."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from batchgen.cases.schedule import CaseSlot
from batchgen.cases.spec import LENGTH_PATTERN
from batchgen.cases.text import doc_title, first_agent_line
from batchgen.llm.client import Message

# Kept only for legacy prompts (batch_prompt_v2.md, batch_prompt_v3.md) that still contain the
# manual "Generating in chunks" section; batch_prompt_v4.md includes its own request/reply contract.
_LEGACY_CHUNK_HEADING = "## Generating in chunks"
HARNESS_NOTE = """
## Harness note (replaces the "Generating in chunks" section)
- A script calls you, not a person. You cannot create files, and nobody will say "continue".
- Each request lists the exact case IDs to write and each case's pattern position. Write exactly those cases, in that order, and no others.
- Reply with one JSON object of the form {"cases": [ ...case objects... ]} and nothing else: no markdown fences, no comments, no text before or after it.
- Each request also lists the earlier cases. Treat that list as "the earlier chunks in this conversation" for the uniqueness rules.
- Run the self-check on every case before you reply.
"""


def load_system_prompt(prompt_file: Path) -> str:
    """Read the prompt file verbatim; append HARNESS_NOTE only for legacy chunked prompts."""
    text = prompt_file.read_text(encoding="utf-8").strip()
    if _LEGACY_CHUNK_HEADING in text:
        return text + "\n" + HARNESS_NOTE
    return text


def summarize_case(case: dict) -> str:
    """One line per earlier case: ID, doc title, and the agent's self-introduction."""
    intro = " ".join(first_agent_line(case["history"]).split()[:12])
    return f"- {case['id']}: {doc_title(case['doc'])} | {intro}"


DOC_TARGET_CAP = (230, 245)  # boosted doc targets stay below the hard maximum (250)


def doc_request_target(position: int, boost: float) -> tuple[int, int]:
    """The doc length to ask for: the table's target times `boost`, capped below 250 words.

    Models tend to write shorter than asked, so asking for more lands inside the real rule
    (120-250 words), which the code still checks. boost=1.0 asks for the table's numbers.
    """
    low, high = LENGTH_PATTERN[position].doc
    return min(round(low * boost), DOC_TARGET_CAP[0]), min(round(high * boost), DOC_TARGET_CAP[1])


def build_request(
    slots: Sequence[CaseSlot],
    earlier: Sequence[dict],
    feedback: Sequence[str],
    doc_boost: float = 1.0,
) -> str:
    """Build the user message: active domain scope, slot specs, same-domain earlier summaries,
    and retry feedback. Existing test cases are enforced in code rather than stuffed here."""
    lines: list[str] = []

    # 1. Include each active domain's scope description once so the model sees only relevant scope.
    seen_domains: set[str] = set()
    scope_lines: list[str] = []
    for s in slots:
        if s.topic is not None and s.domain not in seen_domains:
            seen_domains.add(s.domain)
            scope_lines.append(f"- {s.domain}: {s.topic.description}")
    if scope_lines:
        lines += ["Domain scope:", *scope_lines, ""]

    # 2. List the exact case slot(s) to generate, with assigned scenario and word counts.
    lines.append("Write these cases now, in this order, with these word counts:")
    for s in slots:
        t = LENGTH_PATTERN[s.position]
        d_low, d_high = doc_request_target(s.position, doc_boost)
        topic_part = (
            f" | sub-area: {s.topic.sub_area}; goal: {s.topic.goal}" if s.topic is not None else ""
        )
        lines.append(
            f"- {s.id} (domain {s.domain}, pattern position {s.position}{topic_part}): "
            f"history ~{t.history[0]}-{t.history[1]} words, doc {d_low}-{d_high} words"
        )
    lines.append("Write each doc to its full length: count its words before you reply.")

    # 3. Pass only earlier accepted cases from the same domain(s) to keep prompt length bounded.
    active_domains = {s.domain for s in slots}
    same_domain = [c for c in earlier if c.get("domain") in active_domains]
    if same_domain:
        lines += [
            "",
            "Earlier cases in the same domain (never reuse their people, companies, plans or plots):",
        ]
        lines += [summarize_case(c) for c in same_domain]

    # 4. On retries, include the exact validation errors from the previous attempt.
    if feedback:
        lines += ["", "Your previous reply for these IDs failed the self-check. Fix every problem:"]
        lines += [f"- {msg}" for msg in feedback]

    lines += ["", 'Reply with {"cases": [...]} only.']
    return "\n".join(lines)


def make_messages(system_prompt: str, request: str) -> list[Message]:
    """The two chat messages for one call: the system prompt and the request."""
    return [{"role": "system", "content": system_prompt}, {"role": "user", "content": request}]
