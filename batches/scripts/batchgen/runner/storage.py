"""JSON files: atomic writes for batch.json/report.json, resume reads, and --existing datasets.

Origin: original generate_batch.py lines 404-412 (load_existing) and lines 629-638
(write_json_atomic, read_json).
Changes: grouped all JSON file read/write helpers into one module; logic unchanged.
"""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from pathlib import Path


def write_json_atomic(path: Path, data: object) -> None:
    """Write to a temp file, then rename, so batch.json is never half-written."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: Path, default: object) -> object:
    """Load JSON from path, or return `default` if the file does not exist."""
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def load_existing(paths: Sequence[Path]) -> list[dict]:
    """Cases from earlier datasets (e.g. the 48 test cases). Used only to avoid reuse."""
    cases: list[dict] = []
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise TypeError(f"{path} must contain a JSON array of cases")
        cases += [c for c in data if isinstance(c, dict) and "doc" in c and "history" in c]
    return cases
