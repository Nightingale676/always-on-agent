import unittest
import tempfile
from pathlib import Path
from action_policy import ActionContext, authorize
from executor import execute_tool
import storage
from tools import validate_tool_call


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
