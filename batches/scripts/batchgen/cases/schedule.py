"""Schedule: which case IDs exist, which pattern position each one uses, and run-number IDs.

Origin: original generate_batch.py lines 142-181 (CaseSlot, build_schedule, chunked,
_RUN_ID, to_run_id, from_run_id).
Changes: moved verbatim; now imports DOMAINS and Domain from batchgen.cases.spec.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from batchgen.cases.spec import DOMAINS, Domain


@dataclass(frozen=True)
class CaseSlot:
    """One case to generate: its ID, domain and pattern position (1-8)."""
    id: str
    domain: str
    position: int  # 1-8, row of LENGTH_PATTERN


def build_schedule(domains: Sequence[Domain] = DOMAINS) -> list[CaseSlot]:
    """All case slots in dataset order: ins_01..ins_16, tel_01.., ..."""
    return [
        CaseSlot(id=f"{d.prefix}_{n:02d}", domain=d.value, position=(n - 1) % 8 + 1)
        for d in domains
        for n in range(1, d.count + 1)
    ]


def chunked(items: Sequence[CaseSlot], size: int) -> Iterator[list[CaseSlot]]:
    """Split the case slots into lists of at most `size` items."""
    for start in range(0, len(items), size):
        yield list(items[start : start + size])


# ---------------------------------------------------------------------------
# Run IDs: the model writes ins_01, the saved file has ins_<run>_01
# ---------------------------------------------------------------------------

_RUN_ID = re.compile(r"^(?P<prefix>[a-z]+)_(?P<run>\d+)_(?P<num>\d{2})$")


def to_run_id(slot_id: str, run: int) -> str:
    """Add the run number to a prompt ID: ins_01 -> ins_<run>_01."""
    prefix, num = slot_id.rsplit("_", 1)
    return f"{prefix}_{run}_{num}"


def from_run_id(run_id: str) -> str:
    """ins_1_01 -> ins_01. IDs without a run number are returned unchanged."""
    m = _RUN_ID.match(run_id)
    return f"{m['prefix']}_{m['num']}" if m else run_id
