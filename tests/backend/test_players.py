from collections.abc import Iterator
from itertools import count
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from retrospeedlab.backend import database
from retrospeedlab.backend.config import PLAYER_SESSION_KEY_MIN_LENGTH, _player_session_key
from retrospeedlab.backend.database import engine, utc_now
from retrospeedlab.backend.highscores import replay
from retrospeedlab.backend.highscores.discord_login import TOKEN_URL, USER_URL
from retrospeedlab.backend.highscores.model import Board, Highscore
from retrospeedlab.backend.main import app
from retrospeedlab.backend.players import identity
from retrospeedlab.backend.players.model import Player
from retrospeedlab.backend.players.session import SESSION_COOKIE
from retrospeedlab.backend.players.store import player_of
from retrospeedlab.backend.seasons.model import ArchivedBoard, SeasonRun
from retrospeedlab.backend.seasons.periods import month_of

from .lake import stream_outbox
from .test_games import COLLECTION
from .test_highscores import GAME_URL, published_games, won_run

API = "https://api.retrospeedlab.com"
WWW = "https://www.retrospeedlab.com"
GAMES = "https://games.retrospeedlab.com"
DISCORD_ID = "4242"
SAME_SITE = {"Origin": WWW}
ADDRESSES = count(1)


@pytest.fixture(autouse=True)
def published() -> Iterator[respx.MockRouter]:
    with Session(engine) as session:
        session.execute(delete(Player))
        session.execute(delete(SeasonRun))
        session.commit()
    with published_games() as mock:
        mock.post(TOKEN_URL).mock(return_value=httpx.Response(200, json={"access_token": "token"}))
        user = {"id": DISCORD_ID, "username": "ada", "global_name": "Ada", "avatar": "a1b2"}
        mock.get(USER_URL).mock(return_value=httpx.Response(200, json=user))
        yield mock


def browser() -> TestClient:
    return TestClient(app, base_url=API, follow_redirects=False, client=(f"198.51.100.{next(ADDRESSES)}", 50000))


def state_of(location: str) -> str:
    return parse_qs(urlsplit(location).query)["state"][0]


def signed_in(target: str) -> tuple[TestClient, httpx.Response]:
    player = browser()
    discord = player.get("/auth/discord/login", params={"rd": target}).headers["location"]
    return player, player.get("/auth/discord/callback", params={"code": "code", "state": state_of(discord)})


def board_names() -> list[str]:
    stream_outbox(COLLECTION)
    return [entry["name"] for entry in browser().get("/highscores/comet_courier").json()["entries"]]


def test_a_sign_in_on_www_keeps_a_half_year_session_for_both_sites() -> None:
    player, landed = signed_in(f"{WWW}/me")
    cookie = landed.headers["set-cookie"].lower()

    assert landed.headers["location"] == f"{WWW}/me"
    assert all(
        part in cookie
        for part in ("retro_speedlab_player=", "domain=retrospeedlab.com", "max-age=15552000", "httponly", "secure")
    )
    assert "samesite=lax" in cookie
    me = player.get("/players/me").json()
    assert (me["name"], me["board_name"], me["show_name"], me["analytics_id"]) == ("Ada", "Anonymous", False, None)
    assert me["avatar_url"] == f"https://cdn.discordapp.com/avatars/{DISCORD_ID}/a1b2.png?size=64"
    with Session(engine) as session:
        stored = player_of(session, DISCORD_ID)
        assert stored is not None and stored.discord_id == DISCORD_ID


def test_the_sign_in_returns_only_to_our_sites_and_only_in_the_browser_that_started_it() -> None:
    for target in ("https://evil.example.net/", "https://x@games.example.com/", "http://games.example.com/"):
        assert browser().get("/auth/discord/login", params={"rd": target}).status_code == 400
    discord = browser().get("/auth/discord/login", params={"rd": f"{GAMES}/"}).headers["location"]
    assert parse_qs(urlsplit(discord).query)["scope"] == ["identify"]

    stranger = browser().get("/auth/discord/callback", params={"code": "code", "state": state_of(discord)})

    assert stranger.headers["location"] == f"{WWW}/me"
    assert "set-cookie" not in stranger.headers
    assert browser().get("/players/me").json() is None


def test_a_signed_in_player_saves_a_run_without_another_discord_round_trip() -> None:
    player, _ = signed_in(f"{GAMES}/")

    saved = player.post("/highscores/comet_courier/runs", json=won_run(3000), headers={"Origin": GAMES}).json()

    assert saved["sign_in"] is None
    assert (saved["saved"]["outcome"], saved["saved"]["place"]) == ("saved", 1)
    best = player.get("/players/me").json()["bests"]
    assert [(run["game"], run["frames"], run["place"]) for run in best] == [("comet_courier", 3000, 1)]
    assert player.post("/highscores/comet_courier/runs", json=won_run(3000)).status_code == 403


@pytest.mark.parametrize("renew", [False, True])
def test_player_lookup_can_check_out_a_connection_during_replay(renew: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    player, _ = signed_in(f"{GAMES}/")
    if renew:
        monkeypatch.setattr(identity, "RENEW_SECONDS", -1)
    pool_engine = create_engine(engine.url, pool_size=1, max_overflow=0, pool_timeout=0)
    monkeypatch.setattr(database, "engine", pool_engine)
    replayed = replay.replayed

    async def replay_while_reading(cartridge: str, root: Path, inputs: bytes) -> replay.Replay:
        with Session(pool_engine) as session:
            assert player_of(session, DISCORD_ID) is not None
        return await replayed(cartridge, root, inputs)

    monkeypatch.setattr(replay, "replayed", replay_while_reading)
    try:
        response = player.post("/highscores/comet_courier/runs", json=won_run(3000), headers={"Origin": GAMES})
        assert response.status_code == 200, response.text
        assert response.json()["saved"]["outcome"] == "saved"
        assert (SESSION_COOKIE in response.headers.get("set-cookie", "")) == renew
    finally:
        pool_engine.dispose()


def test_a_won_run_signs_the_player_in_while_it_saves() -> None:
    player = browser()
    claim = player.post("/highscores/comet_courier/runs", json=won_run(3000)).json()

    saved = player.get("/auth/discord/callback", params={"code": "code", "state": state_of(claim["sign_in"])})

    assert saved.headers["location"].startswith(f"{GAME_URL}/#highscore=saved&place=1&run=")
    assert player.get("/players/me").json()["bests"][0]["frames"] == 3000


def test_the_board_shows_the_discord_name_only_once_the_player_opts_in() -> None:
    player, _ = signed_in(f"{GAMES}/")
    player.post("/highscores/comet_courier/runs", json=won_run(3000), headers={"Origin": GAMES})
    assert board_names() == ["Anonymous"]

    chosen = player.put("/players/me", json={"show_name": True, "analytics": True}, headers=SAME_SITE).json()

    assert board_names() == ["Ada"]
    assert chosen["board_name"] == "Ada"
    assert len(chosen["analytics_id"]) == 64 and DISCORD_ID not in chosen["analytics_id"]
    assert player.put("/players/me", json={"show_name": False, "analytics": False}).status_code == 403
    assert (
        player.put("/players/me", json={"show_name": False, "analytics": False}, headers={"Origin": API}).status_code
        == 403
    )


def test_a_highscore_holder_from_before_accounts_keeps_the_name_they_agreed_to_show() -> None:
    with Session(engine) as session:
        holder = Highscore(game="comet_courier", version="1.0.0", discord_id=DISCORD_ID, name="Ada", frames=9)
        session.add(holder)
        holder.inputs, holder.set_at = b"", utc_now()
        session.commit()
    player, _ = signed_in(f"{WWW}/me")
    assert player.get("/players/me").json()["show_name"] is True


def test_deleting_the_account_removes_the_player_and_leaves_the_run_on_the_board_anonymously() -> None:
    player, _ = signed_in(f"{GAMES}/")
    player.post("/highscores/comet_courier/runs", json=won_run(3000), headers={"Origin": GAMES})
    player.put("/players/me", json={"show_name": True, "analytics": False}, headers=SAME_SITE)
    archived = Board(**browser().get("/highscores/comet_courier").json()).model_dump(mode="json")
    archived["entries"] = [{"place": 1, "name": "Ada", "ai": False, "frames": 3000, "seconds": 50.0}]
    with Session(engine) as session:
        session.execute(delete(ArchivedBoard))
        session.add(ArchivedBoard(season=month_of(utc_now().date()).name, game="comet_courier", board=archived))
        session.commit()

    deleted = player.delete("/players/me", headers=SAME_SITE)

    assert deleted.status_code == 204
    assert f'{SESSION_COOKIE}=""' in deleted.headers["set-cookie"]
    with Session(engine) as session:
        assert player_of(session, DISCORD_ID) is None
        assert DISCORD_ID not in session.scalars(select(Highscore.discord_id)).all()
        assert session.execute(select(SeasonRun.discord_id, SeasonRun.name)).one()[1] == "Anonymous"
        assert DISCORD_ID not in session.scalars(select(SeasonRun.discord_id)).all()
        assert session.scalars(select(ArchivedBoard.board)).one()["entries"][0]["name"] == "Anonymous"
    assert board_names() == ["Anonymous"]
    assert player.get("/players/me").json() is None
    assert player.delete("/players/me", headers=SAME_SITE).status_code == 401


def test_signing_out_ends_the_session() -> None:
    player, _ = signed_in(f"{WWW}/me")

    assert player.post("/auth/logout", headers={"Origin": "https://stream.example.com"}).status_code == 403
    assert player.post("/auth/logout", headers=SAME_SITE).status_code == 204
    assert player.get("/players/me").json() is None


def test_the_player_session_key_is_its_utf8_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PLAYER_SESSION_KEY", "ä" * PLAYER_SESSION_KEY_MIN_LENGTH)
    assert _player_session_key() == ("ä" * PLAYER_SESSION_KEY_MIN_LENGTH).encode()


def test_a_short_player_session_key_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PLAYER_SESSION_KEY", "k" * (PLAYER_SESSION_KEY_MIN_LENGTH - 1))
    with pytest.raises(ValueError, match="PLAYER_SESSION_KEY"):
        _player_session_key()


def test_a_missing_player_session_key_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PLAYER_SESSION_KEY")
    with pytest.raises(KeyError, match="PLAYER_SESSION_KEY"):
        _player_session_key()
