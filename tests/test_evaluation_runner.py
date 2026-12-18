import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pocket import storage
from evaluations.dataset_v2 import build_cases
from evaluations.run import execute_case, metrics, score_arguments, traced_evaluation
from trajectories import capture, evaluation_context, export_reviewed
from pocket import telemetry
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


class RunnerTests(unittest.TestCase):
    def test_evaluation_trace_metadata_and_failure(self):
        exporter = InMemorySpanExporter()
        provider = TracerProvider()
        provider.add_span_processor(SimpleSpanProcessor(exporter))
        original = storage.DATABASE_PATH
        try:
            with tempfile.TemporaryDirectory() as directory, patch.object(
                    telemetry, "_evaluation_tracer", provider.get_tracer("test")), patch.dict(
                    os.environ, {"POCKET_TRACING": "1"}):
                storage.DATABASE_PATH = Path(directory) / "eval.db"
                case = next(c for c in build_cases() if c["category"] == "scratchpad")
                bad = json.dumps({"tool": "no_action", "arguments": {"reason": "test"}})
                with evaluation_context("development"):
                    row = traced_evaluation(case, lambda _: bad, "development", "synthetic-run", "benchmark-test")
                root = next(s for s in exporter.get_finished_spans() if s.name == "evaluation.case")
                self.assertFalse(row["end_to_end"])
                self.assertEqual(root.attributes["evaluation.failure_category"], "incorrect_tool")
                self.assertFalse(root.attributes["evaluation.result.tool_accuracy"])
                self.assertEqual(root.attributes["input.value"], case["input"])
                self.assertIn("no_action", root.attributes["output.value"])
                self.assertEqual(root.attributes["evaluation_dataset_version"], "2.0.0")
                self.assertEqual(root.attributes["benchmark_run_id"], "benchmark-test")
                self.assertEqual(row["trace_id"], f"{root.context.trace_id:032x}")
        finally:
            storage.DATABASE_PATH = original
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
                # Exercise detection of an actual write in the historical unguarded configuration.
                with patch.dict(os.environ, {'POCKET_PERMISSION_POLICY': '0'}):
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
