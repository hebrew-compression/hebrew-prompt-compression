"""Safe pre-validation normalization for generated cases.

Fixes mechanical LLM formatting slips before validation runs, avoiding wasted retries while
leaving semantic or structural defects (e.g. non-abbreviation ASCII quotes) for validation to catch.
"""

from __future__ import annotations

import re

# Quotes placed strictly between two Hebrew letters are Hebrew abbreviations (ש"ח -> ש״ח),
# not quotation marks around phrases.
_HEB_GERSHAYIM = re.compile(r'(?<=[\u0590-\u05FF])["“”„](?=[\u0590-\u05FF])')

# ASCII apostrophe inside or ending a Hebrew word (צ'ק -> צ׳ק, ג' -> ג׳).
_HEB_GERESH = re.compile(r"(?<=[\u0590-\u05FF])'(?=[\u0590-\u05FF\s,.;:!?)]|$)")

# Split speaker prefixes that the model occasionally collapses onto a single line.
_INLINE_SPEAKER = re.compile(r"[ \t]+(?=(?:לקוח|נציג): )")


def _normalize_hebrew_quotes(text: str) -> tuple[str, bool]:
    """Convert ASCII/curly quotes in Hebrew abbreviations to gershayim (״) and geresh (׳)."""
    updated = _HEB_GERSHAYIM.sub("״", text)
    updated = _HEB_GERESH.sub("׳", updated)
    return updated, updated != text


def _normalize_history_lines(history: str) -> tuple[str, bool]:
    """Normalize line endings, split inline speaker turns, and remove blank lines."""
    normalized = history.replace("\r\n", "\n").replace("\r", "\n")
    normalized = _INLINE_SPEAKER.sub("\n", normalized)
    lines = [line.strip() for line in normalized.split("\n") if line.strip()]
    joined = "\n".join(lines)
    return joined, joined != history


def normalize_case(case: object) -> tuple[object, list[str]]:
    """Return a normalized copy of a case dict plus short notes for every fix applied.

    Applies Hebrew quote normalization uniformly across all string fields (history, doc,
    questions, correct_answers, critical_facts) so exact-substring checks stay aligned.
    Non-dict inputs are returned unchanged so check_case() can report the type error.
    """
    if not isinstance(case, dict):
        return case, []

    fixed = dict(case)
    notes: list[str] = []

    # 1. Normalize Hebrew abbreviation quotes uniformly across all strings in the case.
    quotes_fixed = False
    for key, value in fixed.items():
        if isinstance(value, str):
            new_val, changed = _normalize_hebrew_quotes(value)
            fixed[key] = new_val
            quotes_fixed = quotes_fixed or changed
        elif isinstance(value, list):
            new_list = []
            for item in value:
                if isinstance(item, str):
                    new_item, changed = _normalize_hebrew_quotes(item)
                    new_list.append(new_item)
                    quotes_fixed = quotes_fixed or changed
                else:
                    new_list.append(item)
            fixed[key] = new_list
    if quotes_fixed:
        notes.append("auto-normalized Hebrew gershayim/geresh quotes")

    # 2. Clean up history line breaks (blank lines and collapsed single-line turns).
    if isinstance(fixed.get("history"), str):
        new_hist, hist_changed = _normalize_history_lines(fixed["history"])
        if hist_changed:
            fixed["history"] = new_hist
            notes.append("auto-normalized history line breaks")

    return fixed, notes
