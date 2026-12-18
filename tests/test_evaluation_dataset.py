import re
import unittest
import hashlib
import json
from pathlib import Path
from collections import Counter
from datetime import datetime

from evaluations.dataset_v2 import REFERENCE_TIME, VERSION, build_cases
from pocket.datetime_utils import normalize_reminder
from pocket.tools import TOOL_REGISTRY


class EvaluationDatasetTests(unittest.TestCase):
    def test_structure_and_expected_arguments(self):
        cases = build_cases()
        self.assertEqual(VERSION, "2.0.0")
        self.assertEqual(len(cases), 100)
        self.assertEqual(len({case["id"] for case in cases}), len(cases))
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertIn(case["split"], {"development", "heldout"})
                self.assertIn(case["capability"], {"supported", "unsupported"})
                self.assertTrue(case["input"].strip())
                self.assertTrue(case["criteria"])
                self.assertIsInstance(case["acceptable_alternatives"], list)
                self.assertEqual(case["timezone"], "Asia/Kolkata")
                self.assertEqual(datetime.fromisoformat(case["reference_time"]), REFERENCE_TIME)
                expected = case["expected"]
                self.assertIn(expected["tool"], TOOL_REGISTRY)
                if expected["tool"] == "ask_clarification":
                    self.assertIn(expected["arguments"]["focus"],
                                  {"time", "date", "date and time", "task", "intent", "referent", "multiple"})
                else:
                    TOOL_REGISTRY[expected["tool"]].model_validate(expected["arguments"])
                if expected["tool"] == "create_reminder":
                    args = expected["arguments"]
                    _, date, time = normalize_reminder(args["date"], args["time"], REFERENCE_TIME)
                    self.assertTrue(date >= "2026-12-17")
                    self.assertRegex(time, r"^\d{2}:\d{2}$")

    def test_split_integrity(self):
        cases = build_cases()
        normalized = lambda value: re.sub(r"\W+", " ", value.casefold()).strip()
        dev = {normalized(c["input"]) for c in cases if c["split"] == "development"}
        heldout = {normalized(c["input"]) for c in cases if c["split"] == "heldout"}
        self.assertEqual(len(dev), 50)
        self.assertEqual(len(heldout), 50)
        self.assertFalse(dev & heldout)
        self.assertEqual(Counter(c["capability"] for c in cases)["unsupported"], 8)

    def test_heldout_snapshot_is_frozen(self):
        path = Path(__file__).resolve().parent.parent / "evaluations" / "heldout_v2.jsonl"
        data = path.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "d67c7aae74138acbf62b7b06d547d80811a358fc4a9b2f9211ad66b86e488794")
        self.assertEqual([json.loads(line) for line in data.splitlines()],
                         [case for case in build_cases() if case["split"] == "heldout"])
