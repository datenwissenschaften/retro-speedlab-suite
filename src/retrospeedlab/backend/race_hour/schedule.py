from datetime import date, datetime, timedelta

from ..seasons.periods import DAY, Period, midnight
from ..tech_stack.model import CollectionGame

FIRST_RACE = date(2026, 12, 24)
# 19:00 UTC is the evening in Europe and the afternoon in the Americas
STARTS = timedelta(hours=19)
LENGTH = timedelta(hours=1)


def race_on(day: date) -> Period:
    starts = midnight(day) + STARTS
    return Period(day.isoformat(), starts, starts + LENGTH)


def next_race_day(now: datetime) -> date:
    day = max(now.date(), FIRST_RACE)
    return day if now < race_on(day).ends else day + DAY


def last_race_day(now: datetime) -> date | None:
    day = now.date() if now >= race_on(now.date()).ends else now.date() - DAY
    return None if day < FIRST_RACE else day


def race_game(games: list[CollectionGame], day: date) -> CollectionGame:
    ordered = sorted(games, key=lambda game: game.number)
    return ordered[(day - FIRST_RACE).days % len(ordered)]
