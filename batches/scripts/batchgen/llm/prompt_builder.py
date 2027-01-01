"""Prompt building: the system prompt (prompt file + harness note) and each chunk's request.

Origin: original generate_batch.py lines 127-134 (HARNESS_NOTE), lines 399-401
(load_system_prompt), lines 415-465 (summarize_case, DOC_TARGET_CAP, doc_request_target,
build_request), and lines 510-512 (make_messages).
Changes: grouped all prompt-building code together (load_existing, lines 404-412, moved
to runner/storage.py); logic unchanged.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from batchgen.cases.schedule import CaseSlot
from batchgen.cases.spec import LENGTH_PATTERN
from batchgen.cases.text import doc_title, first_agent_line
from batchgen.llm.client import Message

HARNESS_NOTE = """
## Harness note (replaces the "Generating in chunks" section)
- A script calls you, not a person. You cannot create files, and nobody will say "continue".
- Each request lists the exact case IDs to write and each case's pattern position. Write exactly those cases, in that order, and no others.
- Reply with one JSON object of the form {"cases": [ ...case objects... ]} and nothing else: no markdown fences, no comments, no text before or after it.
- Each request also lists the earlier cases. Treat that list as "the earlier chunks in this conversation" for the uniqueness rules.
- Run the self-check on every case before you reply.
"""


def load_system_prompt(prompt_file: Path) -> str:
    """Read the prompt file and append the harness note."""
    return prompt_file.read_text(encoding="utf-8").strip() + "\n" + HARNESS_NOTE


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
    existing: Sequence[dict] = (),
    doc_boost: float = 1.0,
) -> str:
    """Build the user message: IDs to write, existing and earlier case summaries, retry feedback."""
    lines = ["Write these cases now, in this order, with these word counts:"]
    for s in slots:
        t = LENGTH_PATTERN[s.position]
        d_low, d_high = doc_request_target(s.position, doc_boost)
        lines.append(
            f"- {s.id} (domain {s.domain}, pattern position {s.position}): "
            f"history ~{t.history[0]}-{t.history[1]} words, doc {d_low}-{d_high} words"
        )
    lines.append("Write each doc to its full length: count its words before you reply.")

    if existing:
        lines += ["", "Existing cases from the earlier dataset (never reuse their people, companies, plans or plots):"]
        lines += [summarize_case(c) for c in existing]

    if earlier:
        lines += ["", "Earlier cases already in this dataset (never reuse their people, companies, plans or plots):"]
        lines += [summarize_case(c) for c in earlier]

    if feedback:
        lines += ["", "Your previous reply for these IDs failed the self-check. Fix every problem:"]
        lines += [f"- {msg}" for msg in feedback]

    lines += ["", 'Reply with {"cases": [...]} only.']
    return "\n".join(lines)


def make_messages(system_prompt: str, request: str) -> list[Message]:
    """The two chat messages for one call: the system prompt and the request."""
    return [{"role": "system", "content": system_prompt}, {"role": "user", "content": request}]
