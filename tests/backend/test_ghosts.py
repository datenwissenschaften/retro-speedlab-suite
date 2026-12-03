import base64
from collections.abc import Iterator

import httpx
import pytest
import respx
from limits import parse
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine, utc_now
from retrospeedlab.backend.ghosts import router
from retrospeedlab.backend.ghosts.model import Attempt
from retrospeedlab.backend.ghosts.store import KEPT_FOR, forget_old_attempts
from retrospeedlab.backend.highscores.discord_login import TOKEN_URL, USER_URL

from .test_highscores import published_games, won_run
from .test_players import DISCORD_ID, GAMES, SAME_SITE, browser, signed_in

DEATHS = "/ghosts/comet_courier/deaths"
ATTEMPTS = "/ghosts/comet_courier/attempts"
FROM_GAMES = {"Origin": GAMES}


@pytest.fixture(autouse=True)
def published() -> Iterator[respx.MockRouter]:
    with Session(engine) as session:
        session.execute(delete(Attempt))
        session.commit()
    with published_games() as mock:
        mock.post(TOKEN_URL).mock(return_value=httpx.Response(200, json={"access_token": "token"}))
        user = {"id": DISCORD_ID, "username": "ada", "global_name": "Ada", "avatar": None}
        mock.get(USER_URL).mock(return_value=httpx.Response(200, json=user))
        yield mock


def attempt(level: int, x: int, died: bool) -> dict[str, object]:
    return {"version": "1.0.0", "level": level, "area": 0, "x": x, "y": 200, "frame": 600, "died": died}


def test_deaths_are_shown_per_level_newest_first_and_anonymous_without_a_session() -> None:
    player = browser()
    for level, x, died in ((0, 40, True), (0, 90, True), (0, 120, False), (1, 300, True)):
        assert player.post(ATTEMPTS, json=attempt(level, x, died)).status_code == 204

    assert player.get(DEATHS, params={"level": 0}).json() == [
        {"area": 0, "x": 90, "y": 200, "name": ""},
        {"area": 0, "x": 40, "y": 200, "name": ""},
    ]
    with Session(engine) as session:
        assert {stored.player_id for stored in session.scalars(select(Attempt))} == {None}


def test_an_attempt_is_checked_before_it_is_kept() -> None:
    player = browser()
    assert player.post(ATTEMPTS, json={**attempt(0, 40, True), "version": "0.9.0"}).status_code == 409
    assert player.post(ATTEMPTS, json={**attempt(0, 40, True), "x": 40000}).status_code == 422
    assert player.post(ATTEMPTS, json={**attempt(0, 40, True), "frame": 0}).status_code == 422
    assert player.post("/ghosts/unknown/attempts", json=attempt(0, 40, True)).status_code == 404
    assert player.get(DEATHS, params={"level": -1}).status_code == 422


def test_attempts_are_rate_limited_per_address(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(router, "ATTEMPTS", parse("2/hour"))
    player = browser()
    codes = [player.post(ATTEMPTS, json=attempt(0, 40, True)).status_code for _ in range(3)]
    assert codes == [204, 204, 429]


def test_a_death_names_the_player_only_while_they_show_their_name_and_forgets_them_with_the_account() -> None:
    player, _ = signed_in(f"{GAMES}/")
    assert player.post(ATTEMPTS, json=attempt(0, 40, True), headers=FROM_GAMES).status_code == 204
    assert [death["name"] for death in player.get(DEATHS, params={"level": 0}).json()] == [""]

    player.put("/players/me", json={"show_name": True, "analytics": False}, headers=SAME_SITE)
    assert [death["name"] for death in player.get(DEATHS, params={"level": 0}).json()] == ["Ada"]

    assert player.delete("/players/me", headers=SAME_SITE).status_code == 204
    assert [death["name"] for death in browser().get(DEATHS, params={"level": 0}).json()] == [""]
    with Session(engine) as session:
        assert [stored.player_id for stored in session.scalars(select(Attempt))] == [None]


def test_attempts_older_than_the_retention_are_deleted() -> None:
    player = browser()
    player.post(ATTEMPTS, json=attempt(0, 40, True))
    player.post(ATTEMPTS, json=attempt(0, 90, True))
    with Session(engine) as session:
        old = update(Attempt).where(Attempt.x == 40).values(created=utc_now() - KEPT_FOR - KEPT_FOR / 30)
        session.execute(old)
        session.commit()

    assert [death["x"] for death in player.get(DEATHS, params={"level": 0}).json()] == [90]
    forget_old_attempts()
    with Session(engine) as session:
        assert [stored.x for stored in session.scalars(select(Attempt))] == [90]


def test_the_ghost_run_is_the_fastest_verified_human_run_on_the_board() -> None:
    assert browser().get("/ghosts/comet_courier/run").status_code == 404
    player, _ = signed_in(f"{GAMES}/")
    player.post("/highscores/comet_courier/runs", json=won_run(3000), headers=FROM_GAMES)

    run = browser().get("/ghosts/comet_courier/run").json()

    assert (run["name"], run["frames"]) == ("Anonymous", 3000)
    assert base64.b64decode(run["inputs"]) == base64.b64decode(str(won_run(3000)["inputs"]))


def test_a_bearer_token_names_no_player_on_an_attempt() -> None:
    headers = {"Authorization": "Bearer token"}

    assert browser().post(ATTEMPTS, json=attempt(0, 40, True), headers=headers).status_code == 204
    assert [death["name"] for death in browser().get(DEATHS, params={"level": 0}).json()] == [""]
