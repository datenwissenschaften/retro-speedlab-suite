from collections.abc import Iterator

import httpx
import pytest
import respx
from limits import parse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.highscores.discord_login import TOKEN_URL, USER_URL
from retrospeedlab.backend.lakehouse.outbox import LakeEvent
from retrospeedlab.backend.ratings import router
from retrospeedlab.backend.ratings.model import GameRating
from retrospeedlab.topics import GAME_RATINGS

from .test_highscores import published_games
from .test_players import DISCORD_ID, GAMES, SAME_SITE, browser, signed_in

RATINGS = "/games/comet_courier/ratings"
FROM_GAMES = {"Origin": GAMES}
VISIT = "0f8fad5b-d9cb-469f-a165-70867728950e"
CATEGORIES = ("gameplay", "graphics", "sound", "controls", "fun")


@pytest.fixture(autouse=True)
def published() -> Iterator[respx.MockRouter]:
    with Session(engine) as session:
        session.execute(delete(GameRating))
        session.commit()
    with published_games() as mock:
        mock.post(TOKEN_URL).mock(return_value=httpx.Response(200, json={"access_token": "token"}))
        user = {"id": DISCORD_ID, "username": "ada", "global_name": "Ada", "avatar": None}
        mock.get(USER_URL).mock(return_value=httpx.Response(200, json=user))
        yield mock


def rating(visit: str, score: int) -> dict[str, object]:
    return {"version": "1.0.0", "visit": visit, **dict.fromkeys(CATEGORIES, score), "take": None}


def stored() -> list[GameRating]:
    with Session(engine) as session:
        return list(session.scalars(select(GameRating).order_by(GameRating.id)))


def test_a_rating_for_the_served_version_is_stored_and_counted_in_the_summary() -> None:
    player = browser()
    assert player.post(RATINGS, json=rating(VISIT, 4)).status_code == 204
    assert (
        player.post(RATINGS, json={**rating("second-visit", 2), "sound": 5, "take": "express_lane"}).status_code == 204
    )

    summary = browser().get(RATINGS).json()

    means = {"gameplay": 3.0, "graphics": 3.0, "sound": 4.5, "controls": 3.0, "fun": 3.0}
    assert summary == [{"version": "1.0.0", "ratings": 2, "means": means}]
    assert [row.take for row in stored()] == [None, "express_lane"]


def test_the_same_visit_rating_again_replaces_its_earlier_rating() -> None:
    player = browser()
    player.post(RATINGS, json=rating(VISIT, 1))
    player.post(RATINGS, json=rating(VISIT, 5))

    assert [(row.visit, row.fun) for row in stored()] == [(VISIT, 5)]
    assert browser().get(RATINGS).json()[0]["ratings"] == 1


@pytest.mark.parametrize(
    "change",
    [{"fun": 0}, {"fun": 6}, {"fun": 4.5}, {"version": "0.9.0"}, {"visit": ""}, {"mood": 3}],
    ids=["below one", "above five", "half a star", "another version", "no visit", "unknown field"],
)
def test_a_rating_outside_the_scale_or_for_another_version_is_refused(change: dict[str, object]) -> None:
    assert browser().post(RATINGS, json={**rating(VISIT, 3), **change}).status_code == 422
    assert stored() == []


def test_a_rating_missing_a_category_or_for_an_unknown_game_is_refused() -> None:
    missing = {key: value for key, value in rating(VISIT, 3).items() if key != "controls"}

    assert browser().post(RATINGS, json=missing).status_code == 422
    assert browser().post("/games/unknown/ratings", json=rating(VISIT, 3)).status_code == 422
    assert stored() == []


def test_ratings_are_rate_limited_per_address(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(router, "RATINGS", parse("2/hour"))
    player = browser()

    codes = [player.post(RATINGS, json=rating(f"visit-{number}", 3)).status_code for number in range(3)]

    assert codes == [204, 204, 429]


def test_a_signed_in_rating_carries_the_player_until_the_account_is_deleted() -> None:
    player, _ = signed_in(f"{GAMES}/")
    assert player.post(RATINGS, json=rating(VISIT, 4), headers=FROM_GAMES).status_code == 204
    browser().post(RATINGS, json=rating("signed-out", 4))
    assert [row.player_id is None for row in stored()] == [False, True]

    assert player.delete("/players/me", headers=SAME_SITE).status_code == 204
    assert [row.player_id for row in stored()] == [None, None]


def test_every_rating_reaches_the_lake_without_the_player() -> None:
    player, _ = signed_in(f"{GAMES}/")
    player.post(RATINGS, json=rating(VISIT, 4), headers=FROM_GAMES)

    with Session(engine) as session:
        events = list(session.scalars(select(LakeEvent).where(LakeEvent.topic == GAME_RATINGS)))

    assert [event.key for event in events] == [f"comet_courier/1.0.0/{VISIT}"]
    assert "player_id" not in events[0].payload
    assert events[0].payload["fun"] == 4 and events[0].payload["take"] is None
