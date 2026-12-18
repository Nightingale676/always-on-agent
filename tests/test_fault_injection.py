"""Deterministic fault tests, independent of a live language model."""
import unittest
from unittest.mock import patch

from pocket.agent import run_with_repair
from pocket.executor import execute_tool
from pocket.tools import validate_tool_call
from pocket.action_policy import ActionContext


class FaultInjectionTests(unittest.TestCase):
    def test_malformed_json_then_valid_response_is_repaired(self):
        replies = iter(['{"tool":', '{"tool":"no_action","arguments":{"reason":"none"}}'])
        messages = []
        def generate(history):
            messages.append(list(history))
            return next(replies)
        self.assertEqual(run_with_repair("Hello", generate).tool, "no_action")
        self.assertIn("Validation error", messages[1][-1]["content"])

    def test_missing_arguments_then_corrected_reminder(self):
        replies = iter(['{"tool":"create_reminder","arguments":{"time":"10am"}}',
                        '{"tool":"create_reminder","arguments":{"task":"read","date":"tomorrow","time":"10am"}}'])
        result = run_with_repair("Remind me to read tomorrow at 10am", lambda _: next(replies))
        self.assertEqual(result.arguments.task, "read")

    def test_invalid_response_exhausts_retry_limit(self):
        with self.assertRaises(RuntimeError):
            run_with_repair("Hello", lambda _: "not json", max_attempts=2)

    def test_execution_failure_propagates(self):
        call = validate_tool_call({"tool": "add_scratchpad", "arguments": {"text": "read"}})
        with patch("pocket.executor.add_scratchpad_item", side_effect=OSError("synthetic failure")), patch(
                "pocket.executor.get_scratchpad_items", return_value=[]):
            with self.assertRaises(OSError):
                execute_tool(call, ActionContext('direct_user', 'Add read to my scratchpad'))
