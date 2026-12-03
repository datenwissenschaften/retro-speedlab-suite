import math
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

NOT_YET = "—"
BYTE_UNITS = ("B", "KB", "MB", "GB", "TB")
BYTES_PER_UNIT = 1024
COMPACT_UNITS = ("", "K", "M", "B", "T")
COMPACT_STEP = 1000
COMPACT_DIGITS = 3
SECONDS_PER_MINUTE = 60
MINUTES_PER_HOUR = 60
HOURS_PER_DAY = 24
PERCENT = 100


def fixed(value: float, digits: int) -> str:
    return str(Decimal(value).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def rounded(value: float) -> int:
    return math.floor(value + 0.5)


def count_label(count: int) -> str:
    return f"{count:,}"


def counted(count: int, noun: str) -> str:
    return f"{count} {noun if count == 1 else f'{noun}s'}"


def bytes_label(size: int) -> str:
    unit = min(len(BYTE_UNITS) - 1, int(math.log(max(size, 1)) / math.log(BYTES_PER_UNIT)))
    if unit == 0:
        return f"{size} {BYTE_UNITS[0]}"
    return f"{fixed(size / BYTES_PER_UNIT**unit, 1)} {BYTE_UNITS[unit]}"


def duration_label(seconds: float) -> str:
    if seconds < SECONDS_PER_MINUTE:
        return f"{fixed(seconds, 1)} s"
    minutes = rounded(seconds / SECONDS_PER_MINUTE)
    if minutes < MINUTES_PER_HOUR:
        return f"{minutes} min"
    return f"{minutes // MINUTES_PER_HOUR} h {minutes % MINUTES_PER_HOUR} min"


def age_label(at: datetime, now: datetime) -> str:
    minutes = max(0, rounded((now - at).total_seconds() / SECONDS_PER_MINUTE))
    if minutes < 1:
        return "just now"
    if minutes < MINUTES_PER_HOUR:
        return f"{minutes} min ago"
    hours = rounded(minutes / MINUTES_PER_HOUR)
    if hours < HOURS_PER_DAY:
        return f"{hours} h ago"
    return f"{rounded(hours / HOURS_PER_DAY)} d ago"


def compact_label(value: float) -> str:
    unit = min(len(COMPACT_UNITS) - 1, int(math.log10(max(abs(value), 1)) // COMPACT_DIGITS))
    shown = Decimal(fixed(value / COMPACT_STEP**unit, 1))
    if abs(shown) >= COMPACT_STEP and unit < len(COMPACT_UNITS) - 1:
        unit += 1
        shown = Decimal(fixed(value / COMPACT_STEP**unit, 1))
    return f"{shown.normalize():f}{COMPACT_UNITS[unit]}"


def share_label(share: float) -> str:
    return f"{fixed(share * PERCENT, 1)}%"


def dollars(value: float) -> str:
    return f"${fixed(value, 2)}"


def tenths(value: float) -> str:
    return fixed(value, 1)


def sentence_case(name: str) -> str:
    spaced = name.replace("_", " ")
    return spaced[:1].upper() + spaced[1:]


def game_title(titles: dict[str, str], slug: str) -> str:
    # a lab run can outlive its game, so its slug still names it
    return titles[slug] if slug in titles else slug
