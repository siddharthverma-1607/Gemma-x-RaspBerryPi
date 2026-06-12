import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


def parse_relative_date(text: str, timezone_name: str = "Asia/Kolkata") -> str | None:
    lower = text.lower()
    tz = ZoneInfo(timezone_name or "Asia/Kolkata")
    today = datetime.now(tz).date()

    if re.search(r"\btomorrow\b", lower):
        return (today + timedelta(days=1)).isoformat()

    match = re.search(r"\bnext\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", lower)
    if match:
        target = WEEKDAYS[match.group(1)]
        days_ahead = (target - today.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        return (today + timedelta(days=days_ahead)).isoformat()

    iso_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if iso_match:
        return iso_match.group(1)

    return None
