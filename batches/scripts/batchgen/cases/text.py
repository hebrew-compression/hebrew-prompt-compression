"""Reading pieces of a case: word counts, the doc title and the company the agent names.

Origin: original generate_batch.py lines 196-241 (word_count, in_range, doc_title,
first_agent_line, _GENERIC_COMPANY_WORDS, _INTRO, _norm_word, company_key).
Changes: extracted from the validation section so cases/validation.py, llm/prompt_builder.py,
and view_batch.py can share these helpers; logic unchanged.
"""

from __future__ import annotations

import re

from batchgen.cases.spec import AGENT


def word_count(text: str) -> int:
    """Number of words, counted by splitting on whitespace (as the prompt defines it)."""
    return len(text.split())


def in_range(value: int, bounds: tuple[int, int], tolerance: float = 0.0) -> bool:
    """True if value is within (low, high), widened by `tolerance` (0.10 = 10%)."""
    low, high = bounds
    return low * (1 - tolerance) <= value <= high * (1 + tolerance)


def doc_title(doc: str) -> str:
    """The doc's first sentence, 'נושא – שם המסלול/החברה.'"""
    return doc.split(". ", 1)[0].strip()


def first_agent_line(history: str) -> str:
    """The agent's first line in the history, without the 'נציג: ' prefix."""
    for line in history.split("\n"):
        if line.startswith(AGENT):
            return line.removeprefix(AGENT).strip()
    return ""


# Words that describe a kind of company, not its name ("ביטוח", "מוקד" ...).
_GENERIC_COMPANY_WORDS = frozenset(
    ["ביטוח", "חברת", "חברה", "מוקד", "מחלקת", "מחלקה", "שירות", "לקוחות", "תמיכה", "תביעות", "מרכז", "קופת", "חולים", "בנק", "סניף", "צוות", "אגף", "שירותי", "טכנית", "טכני", "תפעול", "גבייה", "בע״מ", "בעמ", "מכירות", "שימור", "הזמנות", "משלוחים", "חשבונות"]
)
_INTRO = re.compile(r"כאן\s+\S+(?:\s+\S+)?\s+מ(?P<company>[^,.!?\n]+)")


def _norm_word(word: str) -> str:
    """Strip punctuation and a leading ה (the), so 'המגן' and 'מגן' compare equal."""
    word = word.strip("'\"׳״-–()[]")
    return word[1:] if word.startswith("ה") and len(word) > 3 else word


def company_key(history: str) -> frozenset[str]:
    """The distinctive words of the company the agent names ('כאן דניאל מביטוח הבית המגן' ->
    {'בית', 'מגן'}). Empty if no company is found or it is only generic ('ממוקד התביעות')."""
    m = _INTRO.search(first_agent_line(history))
    if not m:
        return frozenset()
    words = (_norm_word(w) for w in m["company"].split()[:4])
    generic = {_norm_word(w) for w in _GENERIC_COMPANY_WORDS}
    return frozenset(w for w in words if len(w) > 1 and w not in generic)
