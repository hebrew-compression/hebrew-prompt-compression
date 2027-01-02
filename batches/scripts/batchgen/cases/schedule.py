"""Schedule: which case IDs exist, which pattern position and topic each uses, and run-number IDs."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from batchgen.cases.spec import DOMAINS, Domain
from batchgen.cases.topics import TopicAssignment, TopicBank


@dataclass(frozen=True)
class CaseSlot:
    """One case to generate: its ID, domain, pattern position (1-8), and optional topic."""

    id: str
    domain: str
    position: int  # 1-8, row of LENGTH_PATTERN
    topic: TopicAssignment | None = None


def build_schedule(
    domains: Sequence[Domain] = DOMAINS,
    *,
    per_domain: int | None = None,
    topics: TopicBank | None = None,
    run: int = 1,
) -> list[CaseSlot]:
    """Build all case slots in dataset order, attaching deterministic topics when given."""
    if per_domain is not None and per_domain < 1:
        raise ValueError(f"per_domain must be >= 1, got {per_domain}")

    slots: list[CaseSlot] = []
    for d in domains:
        count = per_domain if per_domain is not None else d.count
        for n in range(1, count + 1):
            topic = (
                topics.assign(d.value, run=run, index_in_domain=n - 1, per_domain=count)
                if topics is not None
                else None
            )
            slots.append(
                CaseSlot(
                    id=f"{d.prefix}_{n:02d}",
                    domain=d.value,
                    position=(n - 1) % 8 + 1,
                    topic=topic,
                )
            )
    return slots


def chunked(items: Sequence[CaseSlot], size: int) -> Iterator[list[CaseSlot]]:
    """Split the case slots into lists of at most `size` items."""
    for start in range(0, len(items), size):
        yield list(items[start : start + size])


# ---------------------------------------------------------------------------
# Run IDs: the model writes ins_01, the saved file has ins_<run>_01
# ---------------------------------------------------------------------------

_RUN_ID = re.compile(r"^(?P<prefix>[a-z]+)_(?P<run>\d+)_(?P<num>\d{2,})$")


def to_run_id(slot_id: str, run: int) -> str:
    """Add the run number to a prompt ID: ins_01 -> ins_<run>_01."""
    prefix, num = slot_id.rsplit("_", 1)
    return f"{prefix}_{run}_{num}"


def from_run_id(run_id: str) -> str:
    """ins_1_01 -> ins_01. IDs without a run number are returned unchanged."""
    m = _RUN_ID.match(run_id)
    return f"{m['prefix']}_{m['num']}" if m else run_id
