"""Dataset spec: domains, key order, the length/style table and the hard limits.

Origin: original generate_batch.py lines 68-125 (Domain, DOMAINS, KEY_ORDER, LengthTarget,
LENGTH_PATTERN, DOC_WORDS, HISTORY_TURNS, N_QUESTIONS, FACTS_COUNT, ANSWER_WORDS,
CUSTOMER, AGENT, FORBIDDEN_QUOTES).
Changes: moved verbatim; HARNESS_NOTE (lines 127-134) was moved to llm/prompt_builder.py
so this file contains only dataset rules.

Keep in sync with the prompt file (batches/prompts/batch_prompt_v2.md): the prompt tells the
model these rules, and cases/validation.py checks them in code.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Domain:
    """One domain of the dataset: ID prefix, 'domain' value and number of cases."""
    prefix: str  # ID prefix, e.g. "ins" -> ins_01
    value: str  # value of the "domain" key
    count: int


DOMAINS: tuple[Domain, ...] = (
    Domain("ins", "insurance", 16),
    Domain("tel", "telecom", 16),
    Domain("bank", "banking", 16),
    Domain("health", "health_fund", 16),
    Domain("shop", "online_shopping", 16),
    Domain("util", "utilities", 16),
    Domain("it", "it_support", 16),
    Domain("travel", "travel", 16),
)

KEY_ORDER: tuple[str, ...] = (
    "id",
    "domain",
    "history",
    "doc",
    "questions",
    "correct_answers",
    "critical_facts",
)


@dataclass(frozen=True)
class LengthTarget:
    """Word-count targets (min, max) for one pattern position."""

    total: tuple[int, int]
    history: tuple[int, int]
    doc: tuple[int, int]


# "Length and style pattern" table, positions 1-8 (09-16 repeat it).
LENGTH_PATTERN: dict[int, LengthTarget] = {
    1: LengthTarget(total=(220, 275), history=(100, 120), doc=(130, 160)),
    2: LengthTarget(total=(350, 430), history=(190, 220), doc=(170, 210)),
    3: LengthTarget(total=(560, 680), history=(390, 450), doc=(180, 230)),
    4: LengthTarget(total=(210, 250), history=(60, 80), doc=(140, 160)),
    5: LengthTarget(total=(350, 410), history=(180, 200), doc=(160, 190)),
    6: LengthTarget(total=(230, 270), history=(95, 110), doc=(130, 160)),
    7: LengthTarget(total=(360, 410), history=(200, 230), doc=(150, 180)),
    8: LengthTarget(total=(580, 680), history=(390, 450), doc=(180, 220)),
}

DOC_WORDS = (120, 250)  # hard rule for every doc
HISTORY_TURNS = (4, 8)
N_QUESTIONS = 3
FACTS_COUNT = (8, 15)
ANSWER_WORDS = (1, 8)
CUSTOMER, AGENT = "לקוח: ", "נציג: "
FORBIDDEN_QUOTES = ('"', "“", "”", "„")  # " “ ” „
