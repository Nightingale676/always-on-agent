import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo


AGENT_TIMEZONE = ZoneInfo("Asia/Kolkata")


def _parse_date(value: str, today: date) -> date:
    normalized = value.strip().lower()
    if normalized == "today":
        return today
    if normalized == "tomorrow":
        return today + timedelta(days=1)

    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError as error:
        raise ValueError(
            "Date must be 'today', 'tomorrow', or YYYY-MM-DD"
        ) from error


def _parse_time(value: str) -> time:
    cleaned = value.strip().upper().replace(".", ":")
    cleaned = re.sub(r"\s+", " ", cleaned)

    for format_string in (
        "%H:%M",
        "%I:%M %p",
        "%I:%M%p",
        "%I %p",
        "%I%p",
        "%H",
    ):
        try:
            return datetime.strptime(cleaned, format_string).time()
        except ValueError:
            continue

    raise ValueError("Time must look like 10:00, 10am, or 10:30 PM")


def normalize_reminder(date_text: str, time_text: str, now: datetime | None = None):
    """Return a stable ISO timestamp and normalized date/time strings."""
    current = now.astimezone(AGENT_TIMEZONE) if now else datetime.now(AGENT_TIMEZONE)
    reminder_date = _parse_date(date_text, current.date())
    reminder_time = _parse_time(time_text)
    scheduled = datetime.combine(reminder_date, reminder_time, AGENT_TIMEZONE)

    return (
        scheduled.isoformat(),
        scheduled.date().isoformat(),
        scheduled.strftime("%H:%M"),
    )
