from datetime import date, timedelta
from statistics import fmean
from typing import Literal

from pydantic import BaseModel

from retrospeedlab.daily_numbers import GROUPS, DailyMetric, Way

from .lake import Row

WEEK = 7
# a move of at most this many percent against the week before counts as flat
FLAT_PERCENT = 5.0
DIGITS = 2
PERCENT = 100.0
DAY = timedelta(days=1)

Direction = Literal["up", "down", "flat"]


class DailyNumber(BaseModel):
    label: str
    yesterday: float | None
    rolling_7d: float | None
    change_percent: float | None
    direction: Direction | None
    good_when: Way
    unit: str


class DailyGroup(BaseModel):
    name: str
    items: list[DailyNumber]


class DailyNumbers(BaseModel):
    day: date
    groups: list[DailyGroup]


def week_up_to(values: dict[date, float], last: date) -> float | None:
    found = [values[last - back * DAY] for back in range(WEEK) if last - back * DAY in values]
    return fmean(found) if found else None


def rounded(value: float | None) -> float | None:
    return None if value is None else round(value, DIGITS)


def change_of(yesterday: float | None, before: float | None) -> float | None:
    if yesterday is None or before is None or before == 0:
        return None
    return (yesterday - before) / abs(before) * PERCENT


def direction_of(yesterday: float | None, before: float | None, change: float | None) -> Direction | None:
    if yesterday is None or before is None:
        return None
    if change is None:
        return "flat" if yesterday == before else "up" if yesterday > before else "down"
    if abs(change) <= FLAT_PERCENT:
        return "flat"
    return "up" if change > 0 else "down"


def daily_number(metric: DailyMetric, values: dict[date, float], day: date) -> DailyNumber:
    yesterday = values[day] if day in values else None
    before = week_up_to(values, day - DAY)
    change = change_of(yesterday, before)
    return DailyNumber(
        label=metric.label,
        yesterday=rounded(yesterday),
        rolling_7d=rounded(week_up_to(values, day)),
        change_percent=rounded(change),
        direction=direction_of(yesterday, before, change),
        good_when=metric.good_when,
        unit=metric.unit,
    )


def daily_numbers(found: list[Row], day: date) -> DailyNumbers:
    values: dict[str, dict[date, float]] = {}
    for row in found:
        values.setdefault(row["metric"], {})[row["date"]] = row["value"]
    groups = [
        DailyGroup(
            name=name,
            items=[daily_number(metric, values[metric.key] if metric.key in values else {}, day) for metric in metrics],
        )
        for name, metrics in GROUPS.items()
    ]
    return DailyNumbers(day=day, groups=groups)
