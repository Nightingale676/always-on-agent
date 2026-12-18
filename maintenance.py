import argparse
from datetime import datetime, timedelta

from pocket.datetime_utils import AGENT_TIMEZONE
from pocket.storage import evict_completed_reminders, evict_memories


def main():
    parser = argparse.ArgumentParser(description="Always On storage maintenance")
    parser.add_argument("--max-memories", type=int, default=100)
    parser.add_argument("--completed-reminder-days", type=int, default=7)
    args = parser.parse_args()

    now = datetime.now(AGENT_TIMEZONE)
    removed_memories = evict_memories(args.max_memories, now)
    removed_reminders = evict_completed_reminders(
        now - timedelta(days=args.completed_reminder_days)
    )

    print(
        f"Evicted {removed_memories} memories and "
        f"{removed_reminders} completed reminders."
    )


if __name__ == "__main__":
    main()
