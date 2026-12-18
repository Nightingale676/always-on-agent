import json
import argparse
import time
from pocket.telemetry import traced, span

from pocket.notifier import ConsoleNotifier, Notifier
from pocket.storage import (
    add_event,
    claim_pending_event,
    complete_event,
    fail_event,
    get_due_reminders,
    mark_reminder_completed,
)


@traced("worker.poll")
def run_once(notifier: Notifier | None = None):
    notifier = notifier or ConsoleNotifier()
    due_reminders = get_due_reminders()

    for reminder in due_reminders:
        add_event(
            "reminder_due",
            json.dumps(
                {
                    "reminder_id": reminder["id"],
                    "task": reminder["task"],
                    "date": reminder["date"],
                    "time": reminder["time"],
                }
            ),
            deduplication_key=f"reminder_due:{reminder['id']}",
        )

    processed = 0
    while event := claim_pending_event():
        with span("worker.event", **{"event.id": event["id"], "event.type": event["event_type"]}):
            try:
                if event["event_type"] != "reminder_due":
                    raise ValueError(f"Unsupported event type: {event['event_type']}")
                payload = json.loads(event["payload"])
                notifier.notify("Reminder due", f"{payload['task']} ({payload['date']} at {payload['time']})")
                mark_reminder_completed(payload["reminder_id"])
                complete_event(event["id"])
                processed += 1
            except Exception as error:
                fail_event(event["id"], str(error))
                raise

    return processed


def main():
    parser = argparse.ArgumentParser(description="Always On reminder worker")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Check once and exit",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=30,
        help="Seconds between checks in continuous mode",
    )
    args = parser.parse_args()

    if args.once:
        run_once()
        return

    print(
        f"Reminder worker running; checking every {args.interval} seconds. "
        "Press Ctrl+C to stop.",
        flush=True,
    )
    while True:
        run_once()
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
