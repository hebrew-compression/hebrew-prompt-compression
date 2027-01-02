"""Unit tests for topics.json loading, Latin-square assignment, schedule, and prompt building."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from batchgen.cases.schedule import build_schedule  # noqa: E402
from batchgen.cases.spec import DOMAINS  # noqa: E402
from batchgen.cases.topics import load_topics  # noqa: E402
from batchgen.llm.prompt_builder import HARNESS_NOTE, build_request, load_system_prompt  # noqa: E402

PROMPT_V2 = REPO_ROOT / "batches" / "prompts" / "batch_prompt_v2.md"
PROMPT_V3 = REPO_ROOT / "batches" / "prompts" / "batch_prompt_v3.md"
PROMPT_V4 = REPO_ROOT / "batches" / "prompts" / "batch_prompt_v4.md"
TOPICS_FILE = REPO_ROOT / "batches" / "prompts" / "topics.json"


class TestTopicsAndSchedule(unittest.TestCase):
    """Verify topics.json schema, cross-run uniqueness, and per-domain scheduling."""

    def test_topics_file_covers_all_eight_domains(self) -> None:
        bank = load_topics(TOPICS_FILE)
        self.assertEqual(len(bank.goals), 12)
        for domain in DOMAINS:
            self.assertIn(domain.value, bank.domains)
            info = bank.domains[domain.value]
            self.assertTrue(info.description)
            self.assertEqual(len(info.sub_areas), 12)

    def test_assignment_covers_all_144_pairs_without_repeats(self) -> None:
        bank = load_topics(TOPICS_FILE)
        seen: set[tuple[str, str]] = set()
        # 18 runs x 8 cases per domain = 144 cases per domain (1,152 across 8 domains).
        for run in range(1, 19):
            for idx in range(8):
                a = bank.assign("insurance", run=run, index_in_domain=idx, per_domain=8)
                seen.add((a.sub_area, a.goal))
        self.assertEqual(len(seen), 144)

    def test_schedule_per_domain_attaches_topics_and_styles(self) -> None:
        bank = load_topics(TOPICS_FILE)
        slots = build_schedule(per_domain=8, topics=bank, run=2)
        self.assertEqual(len(slots), 64)
        self.assertEqual(slots[0].id, "ins_01")
        self.assertEqual(slots[0].position, 1)
        self.assertEqual(slots[7].id, "ins_08")
        self.assertEqual(slots[7].position, 8)
        self.assertIsNotNone(slots[0].topic)
        with self.assertRaises(ValueError):
            build_schedule(per_domain=0)


class TestPromptBuilder(unittest.TestCase):
    """Verify legacy harness compatibility, domain scope injection, and same-domain filtering."""

    def test_v4_loads_verbatim_without_harness_note(self) -> None:
        text = load_system_prompt(PROMPT_V4)
        self.assertNotIn("## Harness note", text)
        self.assertNotIn("## Generating in chunks", text)
        self.assertIn("## Request and reply format", text)
        self.assertIn("## Self-check for every chunk", text)

    def test_legacy_v2_and_v3_still_receive_harness_note(self) -> None:
        for prompt_path in (PROMPT_V2, PROMPT_V3):
            text = load_system_prompt(prompt_path)
            self.assertIn(HARNESS_NOTE.strip(), text)

    def test_build_request_filters_earlier_to_same_domain_only(self) -> None:
        bank = load_topics(TOPICS_FILE)
        slots = [s for s in build_schedule(per_domain=8, topics=bank, run=1) if s.id == "it_02"]
        earlier = [
            {
                "id": "ins_01",
                "domain": "insurance",
                "history": "לקוח: שלום\nנציג: כאן דני מביטוח הגן",
                "doc": "נושא – ביטוח רכב. טקסט.",
            },
            {
                "id": "it_01",
                "domain": "it_support",
                "history": "לקוח: שלום\nנציג: כאן יעל מקלאוד-אור",
                "doc": "נושא – גיבוי ענן. טקסט.",
            },
        ]
        req = build_request(slots, earlier, feedback=[], doc_boost=1.3)
        self.assertIn("Domain scope:", req)
        self.assertIn("- it_support:", req)
        self.assertNotIn("- insurance:", req)
        self.assertIn("sub-area:", req)
        self.assertIn("goal:", req)
        self.assertIn("it_01:", req)
        self.assertNotIn("ins_01:", req)
        self.assertNotIn("Existing cases", req)


if __name__ == "__main__":
    unittest.main()
