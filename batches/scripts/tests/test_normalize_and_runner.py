"""Unit tests for pre-validation normalization and end-to-end generator integration."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from batchgen.cases.normalize import normalize_case  # noqa: E402
from batchgen.cases.schedule import CaseSlot  # noqa: E402
from batchgen.cases.topics import load_topics  # noqa: E402
from batchgen.cases.validation import check_case  # noqa: E402
from batchgen.llm.client import Message, Reply  # noqa: E402
from batchgen.llm.prompt_builder import load_system_prompt  # noqa: E402
from batchgen.runner.generator import RunConfig, generate_dataset  # noqa: E402

PROMPT_V4 = REPO_ROOT / "batches" / "prompts" / "batch_prompt_v4.md"
TOPICS_FILE = REPO_ROOT / "batches" / "prompts" / "topics.json"


def _make_valid_case(
    *,
    case_id: str = "ins_01",
    domain: str = "insurance",
    company: str = "מגן-שמש",
    ascii_quotes_in_abbrev: bool = False,
    collapsed_history: bool = False,
) -> dict:
    """Build a synthetic case passing all validation rules (optionally with fixable slips)."""
    currency = 'ש"ח' if ascii_quotes_in_abbrev else "ש״ח"
    check_word = "צ'ק" if ascii_quotes_in_abbrev else "צ׳ק"
    sep = " " if collapsed_history else "\n"
    history = sep.join(
        [
            f"לקוח: שלום, שמי עומר כהן ושילמתי 450 {currency} ב-10 באפריל באמצעות {check_word}.",
            f"נציג: שלום עומר, כאן נועה מחברת {company}. אשמח לעזור לך לבדוק את הפוליסה.",
            "לקוח: אני במסלול זהב-פלוס ומספר הפוליסה הוא 77412. האם מגיע לי החזר על התשלום?",
            "נציג: תודה על הפרטים. אני פותח עכשיו את התנאים של מסלול זהב-פלוס כדי לבדוק.",
        ]
    )
    if not collapsed_history:
        history = history.replace("\n", "\n\n")  # exercise blank-line stripping too

    # ~130 words so the doc passes the hard 120-250 word range.
    filler = " ".join(["החברה בודקת כל בקשה בהתאם לנהלים הרשמיים ותקנון השירות העדכני שלה."] * 9)
    doc = (
        f"נושא – תנאי החזר, מסלול זהב-פלוס של {company}. "
        f"החזר כספי בסך עד 300 {currency} יינתן בתנאי שהבקשה הוגשה תוך 30 יום ממועד התשלום. "
        f"תביעות המוגשות לאחר מועד זה אינן מזכות בהחזר כספי בשום מקרה, אלא אם הוצג אישור רפואי. "
        f"תשלום באמצעות {check_word} דורש אישור הפקדה בנקאי. {filler}"
    )
    return {
        "id": case_id,
        "domain": domain,
        "history": history,
        "doc": doc,
        "questions": [
            "מהו גובה ההחזר המקסימלי?",
            "האם תביעה לאחר 30 יום מזכה בהחזר?",
            "מהו מספר הפוליסה של עומר?",
        ],
        "correct_answers": [f"עד 300 {currency}", "אינן מזכות בהחזר כספי", "77412"],
        "critical_facts": [
            "עומר כהן",
            f"450 {currency}",
            "ב-10 באפריל",
            "מסלול זהב-פלוס",
            "77412",
            f"עד 300 {currency}",
            "30 יום",
            "אינן מזכות בהחזר כספי",
            company,
        ],
    }


class _FakeLLM:
    """In-memory ChatClient returning scripted replies and recording sent messages."""

    def __init__(self, replies: list[str]) -> None:
        self._replies = list(replies)
        self.calls: list[list[Message]] = []

    def complete(self, messages: Sequence[Message], max_tokens: int | None) -> Reply:
        self.calls.append(list(messages))
        return Reply(text=self._replies.pop(0), finish_reason="stop")


class TestNormalizeAndRunner(unittest.TestCase):
    """Verify safe pre-validation normalization and end-to-end generator checks."""

    def test_normalize_fixes_hebrew_quotes_and_inline_turns(self) -> None:
        raw = _make_valid_case(ascii_quotes_in_abbrev=True, collapsed_history=True)
        fixed, notes = normalize_case(raw)
        self.assertEqual(len(notes), 2)
        self.assertIsInstance(fixed, dict)
        result = check_case(fixed, CaseSlot(id="ins_01", domain="insurance", position=1))
        self.assertEqual(result.errors, [])
        self.assertIn("450 ש״ח", fixed["history"])
        self.assertIn("צ׳ק", fixed["doc"])
        self.assertEqual(len(fixed["history"].split("\n")), 4)

    def test_normalize_does_not_hide_non_abbreviation_quotes(self) -> None:
        raw = _make_valid_case()
        raw["doc"] = raw["doc"].replace("מסלול זהב-פלוס", '"מסלול זהב-פלוס"')
        fixed, _ = normalize_case(raw)
        result = check_case(fixed, CaseSlot(id="ins_01", domain="insurance", position=1))
        self.assertTrue(any("ASCII or curly double quote" in e for e in result.errors))

    def test_normalize_handles_non_dict_safely(self) -> None:
        val, notes = normalize_case("not-a-dict")
        self.assertEqual(val, "not-a-dict")
        self.assertEqual(notes, [])

    def test_runner_enforces_existing_in_code_without_prompt_stuffing(self) -> None:
        existing_case = _make_valid_case(case_id="ins_01", company="אור-כחול")
        dup_reply = json.dumps({"cases": [_make_valid_case(case_id="ins_01", company="אור-כחול")]}, ensure_ascii=False)
        fresh_reply = json.dumps(
            {"cases": [_make_valid_case(case_id="ins_01", company="מגן-שמש", ascii_quotes_in_abbrev=True)]},
            ensure_ascii=False,
        )
        llm = _FakeLLM([dup_reply, fresh_reply])

        with tempfile.TemporaryDirectory() as tmp:
            summary = generate_dataset(
                llm,
                load_system_prompt(PROMPT_V4),
                Path(tmp),
                RunConfig(run=1, chunk_size=1, per_domain=8, ids=("ins_01",)),
                existing=[existing_case],
                topics=load_topics(TOPICS_FILE),
            )
            self.assertEqual(summary.accepted, 1)
            self.assertEqual(summary.failed_ids, [])
            # Attempt 1 rejected for repeating existing company; attempt 2 normalized and accepted.
            self.assertEqual(len(llm.calls), 2)
            self.assertNotIn("אור-כחול", llm.calls[0][1]["content"])
            self.assertIn("repeats existing", llm.calls[1][1]["content"])


if __name__ == "__main__":
    unittest.main()
