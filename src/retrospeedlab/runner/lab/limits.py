import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import msgspec

PAUSE_FILE = "usage-limit"
RATE_LIMITED = 429
LIMIT_TEXT = re.compile(
    r"\b(weekly|session|usage|daily|5-hour|hourly)\s+limit\b|limit reached|rate.?limit", re.IGNORECASE
)
RESET_TEXT = re.compile(
    r"resets\s+(?:(?P<month>[A-Za-z]{3})\s+(?P<day>\d{1,2}),?\s+)?"
    r"(?P<hour>\d{1,2})(?::(?P<minute>\d{2}))?\s*(?P<half>am|pm)(?:\s*\((?P<zone>[^)]+)\))?",
    re.IGNORECASE,
)
RESET_EPOCH = re.compile(r"\|(\d{10})\b")
RESET_MARGIN = timedelta(minutes=5)
UNKNOWN_RESET_PAUSE = timedelta(hours=1)
HALF_DAY_HOURS = 12
RESULT = "result"


class UsageLimit(Exception):
    def __init__(self, until: datetime) -> None:
        super().__init__(f"Claude usage limit until {until:%Y-%m-%d %H:%M} UTC; the lab skips this window")
        self.until = until


def last_result(log: Path) -> dict[str, Any] | None:
    found: dict[str, Any] | None = None
    for line in log.read_bytes().splitlines():
        try:
            event = msgspec.json.decode(line, type=dict[str, Any])
        except msgspec.DecodeError:
            continue
        if "type" in event and event["type"] == RESULT:
            found = event
    return found


def result_text(result: dict[str, Any]) -> str:
    errors: list[str] = result["errors"] if "errors" in result else []
    return " ".join([result[RESULT] if RESULT in result else "", *errors])


def limited(result: dict[str, Any]) -> bool:
    status = result["api_error_status"] if "api_error_status" in result else None
    return bool(result["is_error"]) and (status == RATE_LIMITED or bool(LIMIT_TEXT.search(result_text(result))))


def reset(text: str, now: datetime) -> datetime | None:
    if epoch := RESET_EPOCH.search(text):
        return datetime.fromtimestamp(int(epoch[1]), UTC)
    if (found := RESET_TEXT.search(text)) is None:
        return None
    try:
        zone = ZoneInfo(found["zone"]) if found["zone"] else UTC
    except ZoneInfoNotFoundError:
        return None
    local = now.astimezone(zone)
    hour = int(found["hour"]) % HALF_DAY_HOURS + (HALF_DAY_HOURS if found["half"].lower() == "pm" else 0)
    moment = local.replace(hour=hour, minute=int(found["minute"] or 0), second=0, microsecond=0)
    if found["month"]:
        moment = moment.replace(month=datetime.strptime(found["month"].title(), "%b").month, day=int(found["day"]))
        return (moment if moment > local else moment.replace(year=moment.year + 1)).astimezone(UTC)
    return (moment if moment > local else moment + timedelta(days=1)).astimezone(UTC)


def usage_limit(log: Path, now: datetime) -> datetime | None:
    result = last_result(log)
    if result is None or not limited(result):
        return None
    until = reset(result_text(result), now)
    return now + UNKNOWN_RESET_PAUSE if until is None else until + RESET_MARGIN


def paused_until(pause: Path, now: datetime) -> datetime | None:
    if not pause.is_file():
        return None
    until = datetime.fromisoformat(pause.read_text(encoding="utf-8"))
    return until if until > now else None
