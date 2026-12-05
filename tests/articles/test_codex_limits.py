from datetime import UTC, datetime
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from repo_steward.limits import RESET_MARGIN, UNKNOWN_RESET_PAUSE

from retrospeedlab.articles.codex import usage_limit

scenarios("features/codex_limits.feature")

MOMENT = "%Y-%m-%d %H:%M"

Desk = dict[str, Any]


@pytest.fixture
def desk() -> Desk:
    return {}


@given(parsers.parse("it is {now} UTC"))
def now_is(desk: Desk, now: str) -> None:
    desk["now"] = datetime.strptime(now, MOMENT).replace(tzinfo=UTC)


@when(parsers.parse('Codex answers "{message}"'))
def answers(desk: Desk, message: str) -> None:
    desk["limit"] = usage_limit(message, desk["now"])


@then(parsers.parse("the articles pause until {reset} UTC plus the margin"))
def pause_until(desk: Desk, reset: str) -> None:
    limit = desk["limit"]
    assert limit is not None and str(limit).startswith("Codex usage limit until")
    assert limit.until == datetime.strptime(reset, MOMENT).replace(tzinfo=UTC) + RESET_MARGIN


@then("the articles pause for an hour")
def pause_an_hour(desk: Desk) -> None:
    limit = desk["limit"]
    assert limit is not None and limit.until == desk["now"] + UNKNOWN_RESET_PAUSE


@then("the articles do not pause")
def no_pause(desk: Desk) -> None:
    assert desk["limit"] is None
