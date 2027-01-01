"""Validation: the prompt's self-check, done in code.

Origin: original generate_batch.py lines 189-193 (CheckResult) and lines 244-391
(_all_strings, _check_structure, _check_history, _check_lengths,
_check_answers_and_facts, check_case, check_uniqueness, ordered_case).
Changes: text helpers (lines 196-241) moved to cases/text.py and imported here;
validation logic unchanged.

Errors reject a case (it is requested again with the error list); warnings are only reported.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from batchgen.cases.schedule import CaseSlot
from batchgen.cases.spec import (
    AGENT,
    ANSWER_WORDS,
    CUSTOMER,
    DOC_WORDS,
    FACTS_COUNT,
    FORBIDDEN_QUOTES,
    HISTORY_TURNS,
    KEY_ORDER,
    LENGTH_PATTERN,
    N_QUESTIONS,
)
from batchgen.cases.text import company_key, doc_title, in_range, word_count


@dataclass
class CheckResult:
    """Problems found in one case: errors reject it, warnings are only reported."""
    errors: list[str] = field(default_factory=list)  # case is rejected and re-requested
    warnings: list[str] = field(default_factory=list)  # case is kept, issue is reported


def _all_strings(case: dict) -> Iterable[str]:
    """Every string in a case, including the strings inside its lists."""
    for value in case.values():
        if isinstance(value, str):
            yield value
        elif isinstance(value, list):
            yield from (v for v in value if isinstance(v, str))


def _check_structure(case: dict, slot: CaseSlot, r: CheckResult) -> None:
    """Check the keys, ID, domain and value types of one case."""
    missing = [k for k in KEY_ORDER if k not in case]
    extra = [k for k in case if k not in KEY_ORDER]
    if missing or extra:
        r.errors.append(f"wrong keys (missing {missing}, extra {extra})")
        return
    if case["id"] != slot.id:
        r.errors.append(f"id is {case['id']!r}, expected {slot.id!r}")
    if case["domain"] != slot.domain:
        r.errors.append(f"domain is {case['domain']!r}, expected {slot.domain!r}")
    for key in ("history", "doc"):
        if not isinstance(case[key], str) or not case[key].strip():
            r.errors.append(f"{key} must be a non-empty string")
    for key in ("questions", "correct_answers", "critical_facts"):
        items = case[key]
        if not isinstance(items, list) or not all(isinstance(x, str) and x.strip() for x in items):
            r.errors.append(f"{key} must be a list of non-empty strings")


def _check_history(history: str, r: CheckResult) -> None:
    """Check turn count, the speaker prefix on every line, and that the customer starts."""
    lines = history.split("\n")
    if not in_range(len(lines), HISTORY_TURNS):
        r.errors.append(f"history has {len(lines)} turns, needs {HISTORY_TURNS[0]}-{HISTORY_TURNS[1]}")
    bad = [i + 1 for i, line in enumerate(lines) if not line.startswith((CUSTOMER, AGENT))]
    if bad:
        r.errors.append(f"history lines {bad} do not start with '{CUSTOMER}' or '{AGENT}'")
    if not lines[0].startswith(CUSTOMER):
        r.errors.append("first history line must be the customer's")


def _check_lengths(case: dict, slot: CaseSlot, strict: bool, tolerance: float, r: CheckResult) -> None:
    """Check the doc's hard word limit and the position's target lengths (warnings unless strict)."""
    hist_words, doc_words = word_count(case["history"]), word_count(case["doc"])
    total = hist_words + doc_words

    if not in_range(doc_words, DOC_WORDS):
        r.errors.append(f"doc has {doc_words} words, needs {DOC_WORDS[0]}-{DOC_WORDS[1]}")

    # The pattern table uses "~" ranges, so these are warnings unless --strict-lengths.
    target = LENGTH_PATTERN[slot.position]
    sink = r.errors if strict else r.warnings
    for name, value, bounds in (
        ("total", total, target.total),
        ("history", hist_words, target.history),
        ("doc", doc_words, target.doc),
    ):
        if not in_range(value, bounds, tolerance):
            sink.append(f"{name} has {value} words, position {slot.position} targets ~{bounds[0]}-{bounds[1]}")


def _check_answers_and_facts(case: dict, r: CheckResult) -> None:
    """Check the 3 questions and answers, Q3 only in the history, and that facts cover the answers."""
    history, doc = case["history"], case["doc"]
    context = f"{history}\n{doc}"
    questions, answers, facts = case["questions"], case["correct_answers"], case["critical_facts"]

    if len(questions) != N_QUESTIONS:
        r.errors.append(f"needs exactly {N_QUESTIONS} questions, got {len(questions)}")
    if len(answers) != N_QUESTIONS:
        r.errors.append(f"needs exactly {N_QUESTIONS} correct_answers, got {len(answers)}")
        return

    for i, answer in enumerate(answers, start=1):
        if not in_range(word_count(answer), ANSWER_WORDS):
            r.errors.append(f"answer {i} has {word_count(answer)} words, needs {ANSWER_WORDS[0]}-{ANSWER_WORDS[1]}")
        if answer not in context:
            r.errors.append(f"answer {i} {answer!r} is not an exact substring of history or doc")

    q3_answer = answers[2]
    if q3_answer not in history or q3_answer in doc:
        r.errors.append(f"answer 3 {q3_answer!r} must appear in the history and not in the doc")

    if not in_range(len(facts), FACTS_COUNT):
        r.errors.append(f"has {len(facts)} critical_facts, needs {FACTS_COUNT[0]}-{FACTS_COUNT[1]}")
    for fact in facts:
        if fact not in context:
            r.errors.append(f"critical_fact {fact!r} is not an exact substring of history or doc")
    for i, answer in enumerate(answers, start=1):
        if not any(answer == f or f in answer or answer in f for f in facts):
            r.errors.append(f"answer {i} {answer!r} is not covered by any critical_fact")


def check_case(case: dict, slot: CaseSlot, *, strict_lengths: bool = False, tolerance: float = 0.10) -> CheckResult:
    """Run self-check items 1-7 on one case. Item 8 (uniqueness) is check_uniqueness."""
    r = CheckResult()
    if not isinstance(case, dict):
        r.errors.append("case is not a JSON object")
        return r

    _check_structure(case, slot, r)
    if r.errors:  # later checks assume the structure is right
        return r

    for text in _all_strings(case):
        if any(q in text for q in FORBIDDEN_QUOTES):
            r.errors.append(f"ASCII or curly double quote inside {text[:40]!r}...; use gershayim ״")
            break

    _check_history(case["history"], r)
    _check_lengths(case, slot, strict_lengths, tolerance, r)
    _check_answers_and_facts(case, r)
    return r


def check_uniqueness(case: dict, accepted: dict[str, dict], existing: Sequence[dict] = ()) -> list[str]:
    """Self-check item 8, approximated: doc titles (company/plan) must not repeat,
    neither within this run nor against the existing cases (--existing)."""
    title = doc_title(case["doc"])
    errors = [
        f"doc title {title!r} repeats {other_id}"
        for other_id, other in accepted.items()
        if doc_title(other["doc"]) == title
    ]
    errors += [
        f"doc title {title!r} repeats existing case {other.get('id', '?')}"
        for other in existing
        if doc_title(other["doc"]) == title
    ]

    # Company named by the agent: reject if its distinctive words equal or contain another's.
    key = company_key(case["history"])
    if key:
        others = [(i, c) for i, c in accepted.items()] + [(f"existing {c.get('id', '?')}", c) for c in existing]
        for other_id, other in others:
            other_key = company_key(other["history"])
            if other_key and (key <= other_key or other_key <= key):
                errors.append(
                    f"the company in the agent's introduction ({' '.join(sorted(key))}) repeats {other_id}; "
                    "use a new company name"
                )
                break
    return errors


def ordered_case(case: dict) -> dict:
    """Return the case with its keys in the required order."""
    return {key: case[key] for key in KEY_ORDER}
