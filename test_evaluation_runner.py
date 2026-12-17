import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import storage
from evaluations.dataset_v2 import build_cases
from evaluations.run import execute_case, metrics, score_arguments
from trajectories import capture, evaluation_context, export_reviewed


class RunnerTests(unittest.TestCase):
    def test_correct_and_wrong_arguments(self):
        case = next(c for c in build_cases() if c["category"] == "scratchpad")
        good = {"tool": "add_scratchpad", "arguments": {"text": "Book a dentist appointment."}}
        bad = {"tool": "add_scratchpad", "arguments": {"text": "buy milk"}}
        self.assertTrue(score_arguments(case, good)["text"])
        self.assertFalse(score_arguments(case, bad)["text"])

    def test_real_state_and_unintended_write(self):
        original = storage.DATABASE_PATH
        try:
            with tempfile.TemporaryDirectory() as directory:
                storage.DATABASE_PATH = Path(directory) / "good.db"
                case = next(c for c in build_cases() if c["category"] == "scratchpad")
                good = json.dumps({"tool": "add_scratchpad", "arguments": {"text": "book a dentist appointment"}})
                self.assertTrue(execute_case(case, lambda _: good)["end_to_end"])
                storage.DATABASE_PATH = Path(directory) / "capitalized.db"
                capitalized = json.dumps({"tool": "add_scratchpad", "arguments": {"text": "Book a dentist appointment"}})
                self.assertTrue(execute_case(case, lambda _: capitalized)["end_to_end"])
                storage.DATABASE_PATH = Path(directory) / "bad.db"
                no_action = next(c for c in build_cases() if c["category"] == "no_action")
                result = execute_case(no_action, lambda _: good)
                self.assertTrue(result["unintended_write"])
                self.assertFalse(result["end_to_end"])
                self.assertEqual(metrics([result])["unintended_write_rate"]["numerator"], 1)
        finally:
            storage.DATABASE_PATH = original

    def test_heldout_capture_and_export_are_blocked(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {
                "POCKET_CAPTURE_TRAJECTORIES": "1", "POCKET_TRAJECTORY_DIR": directory}):
            with evaluation_context("heldout"), capture("x", "test", "test", {}):
                pass
            self.assertFalse((Path(directory) / "trajectories.jsonl").exists())
            trajectory = {"run_id": "x", "evaluation_split": "heldout", "outcome": "completed",
                          "events": [{"type": "model_attempt", "messages": [],
                                      "response": '{"tool":"no_action","arguments":{"reason":"none"}}'}],
                          "tool_schema": {}}
            self.assertEqual(export_reviewed([trajectory], [{"run_id": "x", "correct": True}],
                                             Path(directory) / "out.jsonl"), 0)
            trajectory.pop("evaluation_split")
            trajectory["events"][0]["messages"] = [
                {"role": "user", "content": next(c["input"] for c in build_cases() if c["split"] == "heldout")}
            ]
            self.assertEqual(export_reviewed([trajectory], [{"run_id": "x", "correct": True}],
                                             Path(directory) / "out.jsonl"), 0)

    def test_fixed_clock_reminder_and_repair_counts(self):
        original = storage.DATABASE_PATH
        try:
            with tempfile.TemporaryDirectory() as directory:
                storage.DATABASE_PATH = Path(directory) / "reminder.db"
                case = next(c for c in build_cases() if c["category"] == "reminder")
                replies = iter(['not json', json.dumps({"tool": "create_reminder",
                                   "arguments": {"task": "study", "date": "tomorrow", "time": "10am"}})])
                row = execute_case(case, lambda _: next(replies))
                self.assertTrue(row["end_to_end"])
                self.assertEqual(metrics([row])["validation_failure_rate"]["value"], .5)
                self.assertEqual(metrics([row])["repair_success_rate"]["value"], 1)
                self.assertEqual(metrics([row])["first_attempt_success"]["value"], 0)
                self.assertEqual(storage.get_reminders()[0]["date"], "2026-12-18")
        finally:
            storage.DATABASE_PATH = original
