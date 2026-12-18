import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from pocket import storage
class StorageSafetyTests(unittest.TestCase):
    def test_sql_like_text_is_stored_as_data(self):
        original_path = storage.DATABASE_PATH

        with tempfile.TemporaryDirectory() as directory:
            storage.DATABASE_PATH = Path(directory) / "test.db"
            malicious_text = "'); DROP TABLE memories; --"

            storage.add_memory(malicious_text)
            storage.add_memory("second memory")

            memories = storage.get_memories()
            contents = [memory["content"] for memory in memories]

            self.assertIn(malicious_text, contents)
            self.assertIn("second memory", contents)

        storage.DATABASE_PATH = original_path

    def test_delete_reminder_uses_id(self):
        original_path = storage.DATABASE_PATH

        with tempfile.TemporaryDirectory() as directory:
            storage.DATABASE_PATH = Path(directory) / "test.db"
            storage.add_reminder("test", "2026-11-29", "11:00")
            reminder_id = storage.get_reminders()[0]["id"]

            self.assertTrue(storage.delete_reminder(reminder_id))
            self.assertFalse(storage.get_reminders())

        storage.DATABASE_PATH = original_path

    def test_memory_eviction_keeps_high_importance_entries(self):
        original_path = storage.DATABASE_PATH

        with tempfile.TemporaryDirectory() as directory:
            storage.DATABASE_PATH = Path(directory) / "test.db"
            storage.add_memory("low priority", importance=1)
            storage.add_memory("important preference", importance=5)
            storage.add_memory("medium note", importance=3)

            removed = storage.evict_memories(max_memories=2)
            memories = storage.get_memories()
            contents = [memory["content"] for memory in memories]

            self.assertEqual(removed, 1)
            self.assertIn("important preference", contents)
            self.assertEqual(len(contents), 2)

        storage.DATABASE_PATH = original_path

    def test_event_inbox_deduplicates_and_completes_events(self):
        original_path = storage.DATABASE_PATH

        with tempfile.TemporaryDirectory() as directory:
            storage.DATABASE_PATH = Path(directory) / "test.db"
            first_id = storage.add_event(
                "reminder_due",
                '{"reminder_id": 1}',
                deduplication_key="reminder_due:1",
            )
            duplicate_id = storage.add_event(
                "reminder_due",
                '{"reminder_id": 1}',
                deduplication_key="reminder_due:1",
            )

            self.assertEqual(first_id, duplicate_id)

            event = storage.claim_pending_event()
            self.assertEqual(event["id"], first_id)
            storage.complete_event(first_id)
            self.assertIsNone(storage.claim_pending_event())

        storage.DATABASE_PATH = original_path


if __name__ == "__main__":
    unittest.main()
