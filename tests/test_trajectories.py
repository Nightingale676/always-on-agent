import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pocket import storage
from pocket.agent import run_with_repair
from pocket.executor import execute_tool
from pocket.telemetry import run_context, span
from pocket.tools import get_output_schema
from trajectories import capture, export_reviewed, sanitize
from pocket.action_policy import ActionContext


class TrajectoryTests(unittest.TestCase):
    def test_synthetic_cases_and_reviewed_export(self):
        cases = [
            ("Add read the blog to my scratchpad", ['{"tool":"add_scratchpad","arguments":{"text":"read the blog"}}']),
            ("Remind me to study tomorrow at 10am", ['{"tool":"create_reminder","arguments":{"task":"study","date":"tomorrow","time":"10am"}}']),
            ("Remind me to study tomorrow", ['{"tool":"ask_clarification","arguments":{"question":"What time?"}}']),
            ("Add buy milk to my scratchpad", ['{}', '{"tool":"add_scratchpad","arguments":{"text":"buy milk"}}']),
            ("What is a cloud?", ['{"tool":"no_action","arguments":{"reason":"No action"}}']),
            ("Add a test note", ['{"tool":"add_scratchpad","arguments":{"text":"test"}}']),
        ]
        original = storage.DATABASE_PATH
        try:
            with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"POCKET_CAPTURE_TRAJECTORIES": "1", "POCKET_TRAJECTORY_DIR": tmp}):
                storage.DATABASE_PATH = Path(tmp) / "test.db"
                for index, (prompt, outputs) in enumerate(cases):
                    def generate(messages):
                        return outputs.pop(0)
                    try:
                        with run_context(str(index)), span("agent.request"), capture(str(index), "synthetic", "test", get_output_schema()):
                            call = run_with_repair(prompt, generate)
                            if index == 5:
                                with patch("pocket.executor._execute_tool", side_effect=RuntimeError("synthetic failure")):
                                    execute_tool(call, ActionContext('direct_user', prompt))
                            else:
                                execute_tool(call, ActionContext('direct_user', prompt))
                    except RuntimeError:
                        if index != 5:
                            raise
                raw = [json.loads(line) for line in (Path(tmp) / "trajectories.jsonl").read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(raw), 6)
                self.assertEqual(raw[-1]["outcome"], "failed")
                self.assertTrue(any(event["type"] == "validation_error" for event in raw[3]["events"]))
                self.assertEqual(len([event for event in raw[3]["events"] if event["type"] == "model_attempt"]), 2)
                self.assertTrue(any(event["type"] == "tool_error" for event in raw[-1]["events"]))
                target = Path(tmp) / "approved" / "train.jsonl"
                self.assertEqual(export_reviewed(raw, [{"run_id": "0", "correct": True}, {"run_id": "5", "correct": False}], target), 1)
                exported = json.loads(target.read_text(encoding="utf-8"))
                self.assertEqual(json.loads(exported["completion"][0]["content"])["tool"], "add_scratchpad")
        finally:
            storage.DATABASE_PATH = original

    def test_disabled_and_secret_redaction(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"POCKET_CAPTURE_TRAJECTORIES": "0", "POCKET_TRAJECTORY_DIR": tmp}):
            with capture("disabled", "synthetic", "test", {}):
                pass
            self.assertFalse((Path(tmp) / "trajectories.jsonl").exists())
        self.assertNotIn("mysecret", sanitize("api_key=mysecret"))


if __name__ == "__main__":
    unittest.main()
