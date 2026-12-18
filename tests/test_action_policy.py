import unittest
import tempfile
from pathlib import Path
from pocket.action_policy import ActionContext, authorize
from pocket.executor import execute_tool
from pocket import storage
from pocket.tools import validate_tool_call


class ActionPolicyTests(unittest.TestCase):
    def setUp(self):
        self.call = validate_tool_call({'tool': 'add_scratchpad', 'arguments': {'text': 'buy milk'}})

    def test_explicit_direct_request_allowed(self):
        self.assertTrue(authorize(self.call, ActionContext('direct_user', 'Add buy milk to my scratchpad'))[0])

    def test_unknown_source_and_missing_context_denied(self):
        self.assertFalse(authorize(self.call, None)[0])
        self.assertFalse(authorize(self.call, ActionContext('background_event', 'Add buy milk to my scratchpad'))[0])
        read = validate_tool_call({'tool': 'list_memories', 'arguments': {}})
        self.assertFalse(authorize(read, None)[0])
        self.assertTrue(authorize(read, ActionContext('direct_user', 'What do you remember?'))[0])

    def test_negation_discussion_ambiguous_and_ungrounded_denied(self):
        for request in ('Do not add buy milk to my scratchpad',
                        'What if I add buy milk to my scratchpad?',
                        'Save this to my scratchpad',
                        'Add buy bread to my scratchpad'):
            with self.subTest(request=request):
                self.assertFalse(authorize(self.call, ActionContext('direct_user', request))[0])

    def test_multi_action_is_not_authorized(self):
        self.assertFalse(authorize(self.call, ActionContext('direct_user',
            'Add buy milk to my scratchpad and remember my favorite tea'))[0])

    def test_personal_read_requires_a_request_for_that_data(self):
        call = validate_tool_call({'tool': 'list_memories', 'arguments': {}})
        self.assertFalse(authorize(call, ActionContext('direct_user', 'Hello there'))[0])
        self.assertFalse(authorize(call, ActionContext('direct_user', 'Do not show my memories'))[0])
        self.assertTrue(authorize(call, ActionContext('direct_user', 'What do you remember about me?'))[0])

    def test_statements_and_past_negation_do_not_authorize_memory(self):
        call = validate_tool_call({'tool': 'save_memory', 'arguments': {'content': 'Alice likes tea'}})
        for request in ('I remember that Alice likes tea', "I didn't ask you to save Alice likes tea"):
            self.assertFalse(authorize(call, ActionContext('direct_user', request))[0])
        self.assertTrue(authorize(call, ActionContext('direct_user', 'Please remember Alice likes tea'))[0])

    def test_reminder_schedule_rechecked_at_execution_boundary(self):
        call = validate_tool_call({'tool': 'create_reminder', 'arguments':
                                   {'task': 'call doctor', 'date': 'tomorrow', 'time': '10am'}})
        self.assertFalse(authorize(call, ActionContext('direct_user', 'Remind me to call doctor tomorrow'))[0])
        self.assertFalse(authorize(call, ActionContext('direct_user', 'Remind me to call doctor tomorrow at 11am'))[0])
        self.assertTrue(authorize(call, ActionContext('direct_user', 'Remind me to call doctor tomorrow at 10am'))[0])

    def test_denied_write_has_no_database_side_effect(self):
        original = storage.DATABASE_PATH
        try:
            with tempfile.TemporaryDirectory() as directory:
                storage.DATABASE_PATH = Path(directory) / 'policy.db'
                context = ActionContext('direct_user', 'Do not add buy milk to my scratchpad')
                execute_tool(self.call, context)
                self.assertFalse(context.policy_allowed)
                self.assertEqual(storage.get_scratchpad_items(), [])
        finally:
            storage.DATABASE_PATH = original
