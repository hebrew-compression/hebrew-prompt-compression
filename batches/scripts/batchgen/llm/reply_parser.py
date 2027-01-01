"""Reply parsing: turn the model's reply text into a list of case dicts.

Origin: original generate_batch.py lines 468-499 (_THINK_BLOCK, _CODE_FENCE, parse_cases).
Changes: moved verbatim into its own file; logic unchanged.
"""

from __future__ import annotations

import json
import re

_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)
_CODE_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$")


def parse_cases(reply: str) -> list[dict]:
    """Extract the list of cases from a model reply.

    Accepts {"cases": [...]}, a bare [...] array, or the prompt's fallback format
    (objects separated by commas, with no brackets around them).
    """
    text = _CODE_FENCE.sub("", _THINK_BLOCK.sub("", reply).strip()).strip()

    candidates = [text]
    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if starts:
        start = min(starts)
        end = max(text.rfind("}"), text.rfind("]"))
        candidates.append(text[start : end + 1])
        candidates.append("[" + text[start : end + 1] + "]")

    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and isinstance(data.get("cases"), list):
            return data["cases"]
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and "id" in data:  # a single case
            return [data]
    raise ValueError("no JSON list of cases found (reply may be cut off: lower --chunk-size)")
