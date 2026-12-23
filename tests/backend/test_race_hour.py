import asyncio
import json
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
import respx
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.race_hour import herald
from retrospeedlab.backend.race_hour import router as race_router
from retrospeedlab.backend.race_hour.model import AnnouncedRace
from retrospeedlab.backend.seasons.model import SeasonRun

from .test_highscores import ai_won, client, published
from .test_seasons import NEWS_URL, SETTINGS

scenarios("features/race_hour.feature")

__all__ = ["published"]

SLUGS = {"Comet Courier": "comet_courier", "Blinkwisp": "blinkwisp"}
MOMENT = "%Y-%m-%d %H:%M"
FRAMES_PER_SECOND = 60
AI = "the AI"


def at(moment: str) -> datetime:
    return datetime.strptime(moment, MOMENT).replace(tzinfo=UTC)


def frames(clock: str) -> int:
    minutes, seconds = clock.split(":")
    return round((int(minutes) * 60 + float(seconds)) * FRAMES_PER_SECOND)


@pytest.fixture(autouse=True)
def no_races() -> Iterator[None]:
    with Session(engine) as session:
        for table in (SeasonRun, AnnouncedRace):
            session.execute(delete(table))
        session.commit()
    yield


@pytest.fixture
def posts(published: respx.MockRouter) -> respx.Route:
    return published.post(NEWS_URL).respond(200, json={"id": "1"})


@given(parsers.parse("the AI's record in Comet Courier is {clock}"))
def ai_record(published: respx.MockRouter, clock: str) -> None:
    ai_won(frames(clock))


@given(parsers.parse("these runs were saved in {title}"))
def saved_runs(title: str, datatable: list[list[str]]) -> None:
    with Session(engine) as session:
        for name, clock, moment in datatable[1:]:
            session.add(
                SeasonRun(
                    game=SLUGS[title],
                    version="1.0.0",
                    discord_id=name,
                    name=name,
                    frames=frames(clock),
                    set_at=at(moment),
                )
            )
        session.commit()


@when(parsers.parse("a viewer asks for the race hour at {moment} UTC"), target_fixture="race")
def asks(monkeypatch: pytest.MonkeyPatch, moment: str) -> dict:
    monkeypatch.setattr(race_router, "utc_now", lambda: at(moment))
    response = client.get("/race-hour")
    assert response.status_code == 200
    return response.json()


@then(parsers.parse("the race is {title} from {day} {starts} to {ends} UTC"))
def race_is(race: dict, title: str, day: str, starts: str, ends: str) -> None:
    assert race["board"]["title"] == title
    assert (race["starts"], race["ends"]) == (f"{day}T{starts}:00Z", f"{day}T{ends}:00Z")


@then("the race is live")
def live(race: dict) -> None:
    assert race["live"] is True


@then("the race is not live")
def not_live(race: dict) -> None:
    assert race["live"] is False


@then(parsers.parse("the race board is {entries}"))
def race_board(race: dict, entries: str) -> None:
    shown = [f"{AI if entry['ai'] else entry['name']} {entry['seconds']:.2f}" for entry in race["board"]["entries"]]
    expected = [entry.rsplit(" ", 1) for entry in entries.split(", ")]
    assert shown == [f"{name} {frames(clock) / FRAMES_PER_SECOND:.2f}" for name, clock in expected]


@then(parsers.parse("the last race was won by {name} in {title} with {clock}"))
def last_winner(race: dict, name: str, title: str, clock: str) -> None:
    previous = race["previous"]
    assert (previous["name"], previous["title"], previous["seconds"]) == (name, title, frames(clock) / 60)


@when(parsers.parse("the race herald checks at {moment} UTC twice"))
def herald_checks(monkeypatch: pytest.MonkeyPatch, posts: respx.Route, moment: str) -> None:
    monkeypatch.setattr(herald, "utc_now", lambda: at(moment))
    asyncio.run(herald.check_race(SETTINGS))
    asyncio.run(herald.check_race(SETTINGS))


def embed(call: respx.models.Call) -> dict:
    return json.loads(call.request.read())["embeds"][0]


@then(parsers.parse('#announcements shows one post "{title}"'))
def one_post(posts: respx.Route, title: str) -> None:
    assert [embed(call)["title"] for call in posts.calls] == [title]


@then(parsers.parse('the post says "{text}"'))
def post_says(posts: respx.Route, text: str) -> None:
    assert embed(posts.calls[0])["description"] == text


@then("nothing is posted in #announcements")
def nothing_posted(posts: respx.Route) -> None:
    assert not posts.calls
