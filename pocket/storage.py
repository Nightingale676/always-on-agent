import os
import sqlite3
from datetime import datetime, timedelta
from contextlib import contextmanager
from pathlib import Path

from pocket.datetime_utils import AGENT_TIMEZONE
from pocket.telemetry import span, attributes


DATABASE_PATH = Path(
    os.getenv("ALWAYS_ON_DB", Path(__file__).resolve().parent.parent / "always_on.db")
)


@contextmanager
def connect():
    with span("storage.transaction"):
        with _connect() as connection:
            yield connection


@contextmanager
def _connect():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                deduplication_key TEXT UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                processed_at TEXT,
                error TEXT
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS scratchpad_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        try:
            connection.execute(
                "ALTER TABLE reminders ADD COLUMN completed INTEGER NOT NULL DEFAULT 0"
            )
        except sqlite3.OperationalError as error:
            if "duplicate column name" not in str(error).lower():
                raise
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                importance INTEGER NOT NULL DEFAULT 1,
                confidence REAL NOT NULL DEFAULT 1.0,
                last_accessed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                expires_at TEXT
            )
            """
        )
        for column, definition in (
            ("importance", "INTEGER NOT NULL DEFAULT 1"),
            ("confidence", "REAL NOT NULL DEFAULT 1.0"),
            ("last_accessed_at", "TEXT"),
            ("expires_at", "TEXT"),
        ):
            try:
                connection.execute(
                    f"ALTER TABLE memories ADD COLUMN {column} {definition}"
                )
            except sqlite3.OperationalError as error:
                if "duplicate column name" not in str(error).lower():
                    raise
        connection.execute(
            """
            UPDATE memories
            SET last_accessed_at = CURRENT_TIMESTAMP
            WHERE last_accessed_at IS NULL
            """
        )
        connection.commit()
        try:
            yield connection
        except Exception:
            connection.rollback()
            raise
        else:
            connection.commit()
    finally:
        connection.close()


def add_scratchpad_item(text):
    if not text.strip():
        raise ValueError("Item text must not be empty")
    with connect() as connection:
        item_id = connection.execute(
            "INSERT INTO scratchpad_items (text) VALUES (?)", (text,)
        ).lastrowid
        attributes(**{"scratchpad.item_id": item_id, "storage.operation": "scratchpad.insert"})
        return item_id


def get_scratchpad_items():
    with connect() as connection:
        return connection.execute(
            "SELECT id, text, done FROM scratchpad_items ORDER BY id"
        ).fetchall()


def set_scratchpad_done(item_id, done):
    with connect() as connection:
        return connection.execute(
            "UPDATE scratchpad_items SET done = ? WHERE id = ?",
            (int(done), item_id),
        ).rowcount == 1


def add_reminder(task, date, time):
    with connect() as connection:
        existing = connection.execute(
            """
            SELECT 1 FROM reminders
            WHERE task = ? AND date = ? AND time = ?
            LIMIT 1
            """,
            (task, date, time),
        ).fetchone()
        if existing:
            return False

        connection.execute(
            "INSERT INTO reminders (task, date, time) VALUES (?, ?, ?)",
            (task, date, time),
        )
        return True


def add_memory(content, importance=1, confidence=1.0, expires_at=None):
    if not 1 <= importance <= 5:
        raise ValueError("importance must be between 1 and 5")
    if not 0.0 <= confidence <= 1.0:
        raise ValueError("confidence must be between 0 and 1")

    with connect() as connection:
        connection.execute(
            """
            INSERT INTO memories
                (content, importance, confidence, last_accessed_at, expires_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, ?)
            """,
            (content, importance, confidence, expires_at),
        )


def get_reminders():
    with connect() as connection:
        return connection.execute(
            "SELECT id, task, date, time FROM reminders ORDER BY id"
        ).fetchall()


def get_memories():
    with connect() as connection:
        memories = connection.execute(
            """
            SELECT id, content, created_at, importance, confidence, expires_at
            FROM memories
            WHERE expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP
            ORDER BY importance DESC, last_accessed_at DESC, id DESC
            """
        ).fetchall()
        connection.executemany(
            "UPDATE memories SET last_accessed_at = CURRENT_TIMESTAMP WHERE id = ?",
            [(memory["id"],) for memory in memories],
        )
        return memories


def get_due_reminders(now: datetime | None = None):
    current = now or datetime.now(AGENT_TIMEZONE)
    due = []

    with connect() as connection:
        reminders = connection.execute(
            """
            SELECT id, task, date, time
            FROM reminders
            WHERE completed = 0
            ORDER BY date, time, id
            """
        ).fetchall()

    for reminder in reminders:
        try:
            scheduled = datetime.fromisoformat(
                f"{reminder['date']}T{reminder['time']}:00+05:30"
            )
        except ValueError:
            # Older reminders may contain natural-language dates. They are
            # left untouched until the user recreates them in normalized form.
            continue

        if scheduled <= current:
            due.append(reminder)

    return due


def mark_reminder_completed(reminder_id):
    with connect() as connection:
        connection.execute(
            "UPDATE reminders SET completed = 1 WHERE id = ?",
            (reminder_id,),
        )


def delete_reminder(reminder_id: int):
    """Delete one reminder by its numeric database id."""
    with connect() as connection:
        cursor = connection.execute(
            "DELETE FROM reminders WHERE id = ?",
            (reminder_id,),
        )
        return cursor.rowcount == 1


def evict_completed_reminders(cutoff: datetime):
    with connect() as connection:
        cursor = connection.execute(
            """
            DELETE FROM reminders
            WHERE completed = 1 AND created_at < ?
            """,
            (cutoff.strftime("%Y-%m-%d %H:%M:%S"),),
        )
        return cursor.rowcount


def evict_memories(max_memories: int, now: datetime | None = None):
    if max_memories < 1:
        raise ValueError("max_memories must be at least 1")

    with connect() as connection:
        expired = connection.execute(
            """
            DELETE FROM memories
            WHERE expires_at IS NOT NULL AND expires_at <= CURRENT_TIMESTAMP
            """
        ).rowcount

        keep_ids = connection.execute(
            """
            SELECT id FROM memories
            ORDER BY importance DESC, last_accessed_at DESC, id DESC
            LIMIT ?
            """,
            (max_memories,),
        ).fetchall()
        ids = [memory["id"] for memory in keep_ids]
        if ids:
            placeholders = ", ".join("?" for _ in ids)
            evicted = connection.execute(
                f"DELETE FROM memories WHERE id NOT IN ({placeholders})",
                ids,
            ).rowcount
        else:
            evicted = 0

        return expired + evicted


def add_event(event_type: str, payload: str, deduplication_key: str | None = None):
    with connect() as connection:
        try:
            cursor = connection.execute(
                """
                INSERT INTO events (event_type, payload, deduplication_key)
                VALUES (?, ?, ?)
                """,
                (event_type, payload, deduplication_key),
            )
        except sqlite3.IntegrityError:
            if deduplication_key is None:
                raise
            existing = connection.execute(
                "SELECT id FROM events WHERE deduplication_key = ?",
                (deduplication_key,),
            ).fetchone()
            return existing["id"] if existing else None
        attributes(**{"event.id": cursor.lastrowid, "event.type": event_type})
        return cursor.lastrowid


def claim_pending_event():
    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        event = connection.execute(
            """
            SELECT id, event_type, payload, status, deduplication_key
            FROM events
            WHERE status = 'pending'
            ORDER BY id
            LIMIT 1
            """
        ).fetchone()
        if event is None:
            return None

        connection.execute(
            "UPDATE events SET status = 'processing' WHERE id = ?",
            (event["id"],),
        )
        return event


def complete_event(event_id: int):
    with connect() as connection:
        connection.execute(
            """
            UPDATE events
            SET status = 'completed', processed_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status = 'processing'
            """,
            (event_id,),
        )


def fail_event(event_id: int, error: str):
    with connect() as connection:
        connection.execute(
            """
            UPDATE events
            SET status = 'failed', error = ?, processed_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status = 'processing'
            """,
            (error[:1000], event_id),
        )
