from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

FIRST_SEASON = date(2026, 11, 1)
FIRST_WEEK = date(2026, 11, 23)
FIRST_DAILY = date(2026, 12, 23)
WEEK = timedelta(weeks=1)
DAY = timedelta(days=1)
NEXT_MONTH = timedelta(days=32)
SEASON_FORMAT = "%Y-%m"


@dataclass(frozen=True, slots=True)
class Period:
    name: str
    starts: datetime
    ends: datetime


def midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


def month_of(day: date) -> Period:
    first = day.replace(day=1)
    following = (first + NEXT_MONTH).replace(day=1)
    return Period(first.strftime(SEASON_FORMAT), midnight(first), midnight(following))


def named_season(name: str) -> Period:
    return month_of(datetime.strptime(name, SEASON_FORMAT).date())


def finished_season(now: datetime) -> Period | None:
    season = month_of(month_of(now.date()).starts.date() - DAY)
    return None if season.starts.date() < FIRST_SEASON else season


def week_of(day: date) -> Period:
    monday = day - timedelta(days=day.weekday())
    year, week, _ = monday.isocalendar()
    return Period(f"{year}-W{week:02d}", midnight(monday), midnight(monday + WEEK))


def challenge_number(week: Period) -> int:
    return (week.starts.date() - FIRST_WEEK).days // WEEK.days


def day_of(day: date) -> Period:
    return Period(day.isoformat(), midnight(day), midnight(day + DAY))


def daily_number(day: date) -> int:
    return (day - FIRST_DAILY).days + 1
