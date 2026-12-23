from datetime import date, timedelta
from itertools import pairwise
from typing import Any

from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.backend.database import utc_now
from retrospeedlab.backend.games import collection as collection_module
from retrospeedlab.backend.seasons.challenge import challenge_game
from retrospeedlab.backend.seasons.daily import daily_game
from retrospeedlab.backend.seasons.periods import FIRST_DAILY, daily_number, week_of
from retrospeedlab.backend.tech_stack.model import CollectionGame

from .test_highscores import client, published
from .test_seasons import game, no_seasons, ran

scenarios("features/daily_challenge.feature")

__all__ = ["no_seasons", "published"]

THREE_YEARS = 3 * 365
Picked = list[tuple[date, int, CollectionGame]]


def todays_slug() -> str:
    return daily_game(collection_module.COLLECTION.games, utc_now().date()).slug


@given(parsers.parse("a collection of {count:d} games"), target_fixture="games")
def collection_of(count: int) -> list[CollectionGame]:
    return [game(number, f"game_{number}") for number in range(1, count + 1)]


@when("the dailies of three years from launch day are picked", target_fixture="dailies")
def dailies(games: list[CollectionGame]) -> Picked:
    days = [FIRST_DAILY + timedelta(days=offset) for offset in range(THREE_YEARS)]
    return [(day, daily_number(day), daily_game(games, day)) for day in days]


@then("launch day is daily #1 and each day after counts one up")
def numbered(dailies: Picked) -> None:
    assert [number for _, number, _ in dailies] == list(range(1, THREE_YEARS + 1))


@then("no daily is the game of the day before")
def never_twice(dailies: Picked) -> None:
    assert all(before.slug != after.slug for (_, _, before), (_, _, after) in pairwise(dailies))


@then("no daily is the game of that week's challenge")
def never_the_weekly(games: list[CollectionGame], dailies: Picked) -> None:
    assert all(picked.slug != challenge_game(games, week_of(day)).slug for day, _, picked in dailies)


@then(parsers.parse("every game is a daily within the first {days:d} days"))
def every_game(games: list[CollectionGame], dailies: Picked, days: int) -> None:
    assert {picked.slug for _, _, picked in dailies[:days]} == {listed.slug for listed in games}


@given(parsers.parse('"{name}" saved {first:d} frames in today\'s daily game yesterday and {second:d} frames today'))
def saved_yesterday_and_today(name: str, first: int, second: int) -> None:
    now = utc_now()
    ran(todays_slug(), name, name, first, now - timedelta(days=1))
    ran(todays_slug(), name, name, second, now)


@given(parsers.parse('"{name}" saved {frames:d} frames in today\'s daily game today'))
def saved_today(name: str, frames: int) -> None:
    ran(todays_slug(), name, name, frames, utc_now())


@when("a player asks for today's daily", target_fixture="daily")
def ask() -> dict[str, Any]:
    answer = client.get("/daily")
    assert answer.status_code == 200, answer.text
    return answer.json()


@then("it names today's number and today's daily game")
def todays(daily: dict[str, Any]) -> None:
    assert (daily["number"], daily["board"]["game"]) == (daily_number(utc_now().date()), todays_slug())


@then(parsers.parse('its board lists "{first}" with {one:d} and "{second}" with {two:d} frames'))
def board(daily: dict[str, Any], first: str, one: int, second: str, two: int) -> None:
    assert [(entry["name"], entry["frames"]) for entry in daily["board"]["entries"]] == [(first, one), (second, two)]
