import tempfile
import unittest
from pathlib import Path

from pocket import storage
from scratchpad_bridge import snapshot_messages, send_snapshot
import asyncio
from pocket.agent import run_with_repair
from pocket.executor import execute_tool
from pocket.action_policy import ActionContext


class ScratchpadTests(unittest.TestCase):
    def test_model_call_does_not_save_text_pocket_cannot_sync(self):
        original = storage.DATABASE_PATH
        try:
            with tempfile.TemporaryDirectory() as directory:
                storage.DATABASE_PATH = Path(directory) / "scratchpad.db"
                response = '{"tool":"add_scratchpad","arguments":{"text":"Café"}}'
                call = run_with_repair("Add Café to my scratchpad", lambda _: response)
                execute_tool(call, ActionContext('direct_user', 'Add Café to my scratchpad'))
                self.assertEqual(storage.get_scratchpad_items(), [])
        finally:
            storage.DATABASE_PATH = original

    def test_model_call_saves_item_without_creating_memory(self):
        original = storage.DATABASE_PATH
        try:
            with tempfile.TemporaryDirectory() as directory:
                storage.DATABASE_PATH = Path(directory) / "scratchpad.db"
                response = '{"tool":"add_scratchpad","arguments":{"text":"Read blog"}}'
                call = run_with_repair("Add read blog to my scratchpad", lambda _: response)
                execute_tool(call, ActionContext('direct_user', 'Add read blog to my scratchpad'))
                self.assertEqual(storage.get_scratchpad_items()[0]["text"], "Read blog")
                self.assertEqual(len(storage.get_memories()), 0)
        finally:
            storage.DATABASE_PATH = original

    def test_save_and_set_done_is_idempotent_and_persistent(self):
        original = storage.DATABASE_PATH
        try:
            with tempfile.TemporaryDirectory() as directory:
                storage.DATABASE_PATH = Path(directory) / "scratchpad.db"
                item_id = storage.add_scratchpad_item("Read blog")
                self.assertEqual(snapshot_messages(storage.get_scratchpad_items()),
                                 [b"B:1", b"I:1:0", b"T:Read blog", b"E", b"Z"])
                self.assertTrue(storage.set_scratchpad_done(item_id, True))
                self.assertTrue(storage.set_scratchpad_done(item_id, True))
                self.assertEqual(storage.get_scratchpad_items()[0]["done"], 1)
                self.assertFalse(storage.set_scratchpad_done(item_id + 1, True))
                self.assertTrue(storage.set_scratchpad_done(item_id, False))
                self.assertEqual(storage.get_scratchpad_items()[0]["done"], 0)
        finally:
            storage.DATABASE_PATH = original

    def test_snapshot_chunks_long_text_without_truncation(self):
        text = "A longer scratchpad item " * 4
        messages = snapshot_messages([{"id": 999999, "done": 0, "text": text}])
        self.assertTrue(all(len(message) <= 20 for message in messages))
        self.assertEqual(b"".join(message[2:] for message in messages if message.startswith(b"T:")).decode(), text)
        with self.assertRaises(ValueError):
            snapshot_messages([{"id": 1, "done": 0, "text": "x" * 121}])
        with self.assertRaises(ValueError):
            snapshot_messages([{"id": i + 1, "done": 0, "text": "x"} for i in range(21)])
        self.assertEqual(snapshot_messages([]), [b"B:0", b"Z"])

    def test_snapshot_rejects_unsupported_text_instead_of_losing_it(self):
        with self.assertRaises(ValueError):
            snapshot_messages([{"id": 1, "done": 0, "text": "Café"}])

    def test_snapshot_waits_for_ack_and_preserves_actions(self):
        class Client:
            async def write_gatt_char(self, _uuid, message, response):
                self.writes.append(bytes(message))
                if len(self.writes) == 1:
                    self.queue.put_nowait(b"S:1:1")
                self.queue.put_nowait(b"K")

        async def run():
            client = Client()
            client.writes = []
            client.queue = asyncio.Queue()
            actions = []
            messages = [b"B:0", b"Z"]
            await send_snapshot(client, messages, client.queue, actions)
            self.assertEqual(client.writes, messages)
            self.assertEqual(actions, [b"S:1:1"])
        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
