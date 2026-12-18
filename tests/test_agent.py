import unittest
from datetime import datetime

from pocket.datetime_utils import AGENT_TIMEZONE, normalize_reminder
from pocket.notifier import ConsoleNotifier
from pocket.storage import get_due_reminders

from pocket.agent import run_with_repair


class AgentHarnessTests(unittest.TestCase):
    def test_reminder_datetime_is_normalized(self):
        scheduled, normalized_date, normalized_time = normalize_reminder(
            "tomorrow",
            "10am",
            datetime(2026, 11, 29, 12, 0, tzinfo=AGENT_TIMEZONE),
        )

        self.assertEqual(scheduled, "2026-11-30T10:00:00+05:30")
        self.assertEqual(normalized_date, "2026-11-30")
        self.assertEqual(normalized_time, "10:00")

        _, _, dotted_time = normalize_reminder(
            "2026-11-29",
            "11.15 am",
            datetime(2026, 11, 29, 9, 0, tzinfo=AGENT_TIMEZONE),
        )
        self.assertEqual(dotted_time, "11:15")

    def test_future_reminder_is_not_due(self):
        now = datetime(2026, 11, 29, 12, 0, tzinfo=AGENT_TIMEZONE)
        self.assertEqual(get_due_reminders(now), [])

    def test_console_notifier_has_platform_neutral_interface(self):
        notifier = ConsoleNotifier()
        self.assertTrue(callable(notifier.notify))

    def test_valid_json_string_is_accepted(self):
        response = '{"tool":"no_action","arguments":{"reason":"Question only"}}'

        result = run_with_repair("What is photosynthesis?", lambda messages: response)

        self.assertEqual(result.tool, "no_action")

    def test_invalid_response_is_repaired(self):
        responses = [
            '{"tool":"create_reminder","arguments":{"time":"10am"}}',
            '{"tool":"create_reminder","arguments":{"task":"Study","date":"tomorrow","time":"10am"}}',
        ]

        result = run_with_repair(
            "Remind me to study tomorrow at 10am.",
            lambda messages: responses.pop(0),
        )

        self.assertEqual(result.tool, "create_reminder")
        self.assertEqual(result.arguments.task, "Study")

    def test_retry_limit_stops_infinite_retries(self):
        with self.assertRaises(RuntimeError):
            run_with_repair(
                "Create a reminder.",
                lambda messages: '{"tool":"unknown","arguments":{}}',
                max_attempts=2,
            )

    def test_memory_retrieval_tool_is_valid(self):
        response = '{"tool":"list_memories","arguments":{}}'

        result = run_with_repair("What do you remember about me?", lambda messages: response)

        self.assertEqual(result.tool, "list_memories")

    def test_hallucinated_reminder_time_requires_clarification(self):
        response = '{"tool":"create_reminder","arguments":{"task":"study","date":"tomorrow","time":"10:00"}}'
        result = run_with_repair("Remind me to study tomorrow", lambda messages: response)
        self.assertEqual(result.tool, "ask_clarification")
        self.assertIn("time", result.arguments.question)

    def test_supported_explicit_reminder_time_passes(self):
        response = '{"tool":"create_reminder","arguments":{"task":"study","date":"tomorrow","time":"10:00"}}'
        result = run_with_repair("Remind me to study tomorrow at 10am", lambda messages: response)
        self.assertEqual(result.tool, "create_reminder")

    def test_mismatched_reminder_time_requires_clarification(self):
        response = '{"tool":"create_reminder","arguments":{"task":"study","date":"tomorrow","time":"10:00"}}'
        result = run_with_repair("Remind me to study tomorrow at 11am", lambda messages: response)
        self.assertEqual(result.tool, "ask_clarification")

    def test_ambiguous_hour_requires_clarification(self):
        response = '{"tool":"create_reminder","arguments":{"task":"study","date":"tomorrow","time":"10:00"}}'
        result = run_with_repair("Remind me to study tomorrow at 10", lambda messages: response)
        self.assertEqual(result.tool, "ask_clarification")


if __name__ == "__main__":
    unittest.main()
