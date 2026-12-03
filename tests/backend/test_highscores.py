import asyncio
import base64
import gzip
import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from retrospeedlab.backend import main as backend
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.games.collection import board_line, keeps_board
from retrospeedlab.backend.games.runs import GameRun
from retrospeedlab.backend.highscores import replay, store
from retrospeedlab.backend.highscores import router as highscores
from retrospeedlab.backend.highscores.discord_login import TOKEN_URL, USER_URL, DiscordPlayer
from retrospeedlab.backend.highscores.model import Highscore, VerifiedRun
from retrospeedlab.backend.highscores.store import kept_best
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import GAME_PLAYS, GAMES, ITCH_PLAYS
from retrospeedlab.backend.main import app
from retrospeedlab.backend.players import router as players_router
from retrospeedlab.backend.players.model import Player
from retrospeedlab.backend.share.facts import run_key

from .lake import stream_outbox, write
from .moments import IDLE, speedrun_metadata
from .test_games import COLLECTION, UPLOAD
from .test_games import published as publish_collection

GAMES_URL = "https://games.retrospeedlab.com"
GAME_URL = f"{GAMES_URL}/comet_courier"
FAKE_ENGINE = "fake_engine"
WINNING_FRAME = b"\x80"
FAKE_VERIFIER = """import json
import sys

inputs = sys.stdin.buffer.read()
won_at = len(inputs) if inputs.endswith(b"\\x80") else None
sys.stdout.write(json.dumps({"cartridge": sys.argv[1], "version": "1.0.0", "won_at": won_at}))
"""
API = "https://testserver"
CLAIM_COOKIE = "retro_speedlab_sign_in"


client = TestClient(app, base_url=API)


@contextmanager
def published_games() -> Iterator[respx.MockRouter]:
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(delete(GameRun))
        session.execute(delete(Highscore))
        session.execute(delete(Player))
        session.commit()
    publish_collection(COLLECTION)
    with TemporaryDirectory() as sources, respx.mock(assert_all_called=False) as mock:
        (Path(sources) / FAKE_ENGINE).mkdir()
        (Path(sources) / FAKE_ENGINE / "verify.py").write_text(FAKE_VERIFIER, encoding="utf-8")
        kept = replay.SOURCES, replay.VERIFIER
        replay.SOURCES, replay.VERIFIER = Path(sources), f"{FAKE_ENGINE}.verify"
        try:
            yield mock
        finally:
            replay.SOURCES, replay.VERIFIER = kept


@pytest.fixture(autouse=True)
def published() -> Iterator[respx.MockRouter]:
    highscores.submissions.storage.reset()
    with published_games() as mock:
        yield mock


def ai_won(frames: int) -> None:
    ai_ran(frames, True)


def ai_ran(frames: int, won: bool) -> None:
    metadata = speedrun_metadata(3, frames / 60, None, IDLE)
    metadata["speedrun"]["game"]["id"] = "comet_courier"
    metadata["speedrun"]["won"] = won
    metadata["speedrun"]["updated_at"] = datetime.now(UTC).isoformat()
    body = gzip.compress(json.dumps({"metadata": metadata}).encode())
    assert client.put("/games/comet_courier/snapshot", content=body, headers=UPLOAD).status_code == 204


def won_run(frames: int) -> dict[str, object]:
    inputs = bytes(frames - 1) + WINNING_FRAME
    return {"version": "1.0.0", "frames": frames, "inputs": base64.b64encode(inputs).decode()}


def signed_in(mock: respx.MockRouter, frames: int, discord_id: str, name: str) -> str:
    claim = client.post("/highscores/comet_courier/runs", json=won_run(frames))
    assert claim.status_code == 200, claim.text
    state = parse_qs(urlparse(claim.json()["sign_in"]).query)["state"][0]
    mock.post(TOKEN_URL).mock(return_value=httpx.Response(200, json={"access_token": "token"}))
    user = {"id": discord_id, "username": name.lower(), "global_name": name, "avatar": None}
    mock.get(USER_URL).mock(return_value=httpx.Response(200, json=user))
    saved = client.get("/auth/discord/callback", params={"code": "code", "state": state}, follow_redirects=False)
    return saved.headers["location"]


def sign_in(mock: respx.MockRouter, frames: int, discord_id: str, name: str) -> str:
    location, run = signed_in(mock, frames, discord_id, name).split("&run=")
    assert run
    return location


def test_the_ai_record_sits_on_the_board_of_the_current_version() -> None:
    ai_won(3600)
    stream_outbox(COLLECTION)

    board = client.get("/highscores/comet_courier").json()

    assert (board["version"], board["released"]) == ("1.0.0", "2026-11-14")
    assert board["entries"] == [{"place": 1, "name": "Retro Speedlab AI", "ai": True, "frames": 3600, "seconds": 60.0}]
    assert board["ai_splits"] == [64.69]


def test_a_replayed_win_signed_in_with_discord_joins_the_board_by_its_frames(published: respx.MockRouter) -> None:
    ai_won(3600)

    assert sign_in(published, 3000, "7", "Speedy") == f"{GAME_URL}/#highscore=saved&place=1"
    assert sign_in(published, 3200, "7", "Speedy") == f"{GAME_URL}/#highscore=kept&place=1"
    assert sign_in(published, 4000, "8", "Slow") == f"{GAME_URL}/#highscore=saved&place=3"

    stream_outbox(COLLECTION)
    boards = {board["game"]: board for board in client.get("/highscores").json()}
    entries = boards["comet_courier"]["entries"]
    assert [(entry["place"], entry["name"], entry["frames"]) for entry in entries] == [
        (1, "Anonymous", 3000),
        (2, "Retro Speedlab AI", 3600),
        (3, "Anonymous", 4000),
    ]


def test_the_patches_of_a_minor_version_share_one_board_that_keeps_each_players_fastest_run() -> None:
    runs = [
        ("1.0.0", 3000, "7", "Speedy"),
        ("1.0.1", 2900, "7", "Speedy"),
        ("1.0.1", 3100, "7", "Speedy"),
        ("1.0.1", 3500, "8", "Patched"),
        ("1.1.0", 2000, "9", "Minor"),
        ("2.0.0", 1000, "10", "Major"),
    ]
    with Session(engine) as session:
        for version, frames, discord_id, name in runs:
            run = VerifiedRun(game="comet_courier", version=version, frames=frames, inputs=bytes(frames))
            kept_best(session, run, discord_id, name)
        kept = session.execute(select(Highscore.discord_id, Highscore.version, Highscore.frames)).all()
    stream_outbox(COLLECTION)

    entries = client.get("/highscores/comet_courier").json()["entries"]

    assert sorted(kept) == [("10", "2.0.0", 1000), ("7", "1.0.1", 2900), ("8", "1.0.1", 3500), ("9", "1.1.0", 2000)]
    assert [(entry["place"], entry["name"], entry["frames"]) for entry in entries] == [
        (1, "Speedy", 2900),
        (2, "Patched", 3500),
    ]


def test_a_board_line_is_the_major_and_minor_of_a_strict_semantic_version() -> None:
    assert [board_line(version) for version in ("2.0.0", "2.0.17", "2.1.0", "10.0.3")] == ["2.0", "2.0", "2.1", "10.0"]
    for version in ("2.0", "2.0.0.1", "v2.0.0", "02.0.0", "2.0.x", "2.0.0-rc1", "\uff12.0.0", ""):
        with pytest.raises(ValueError, match="is not MAJOR.MINOR.PATCH"):
            board_line(version)


def test_a_patch_version_keeps_the_board_of_the_version_before_and_a_minor_or_major_one_starts_fresh() -> None:
    assert [keeps_board(version) for version in ("2.0.5", "2.0.1", "2.1.0", "3.0.0")] == [True, True, False, False]


def test_a_game_on_github_that_the_lake_has_not_caught_up_with_gets_a_board_and_takes_a_run(
    published: respx.MockRouter,
) -> None:
    write(GAMES, [])
    lake.served_rows.clear()

    board = client.get("/highscores/comet_courier").json()
    boards = [board["game"] for board in client.get("/highscores").json()]

    assert (board["title"], board["version"]) == ("Comet Courier", "1.0.0")
    assert boards == ["comet_courier", "blinkwisp", "zenith_rush"]
    assert sign_in(published, 3000, "7", "Speedy") == f"{GAME_URL}/#highscore=saved&place=1"
    assert client.get("/highscores/no_such_game").status_code == 404


def test_a_run_the_replay_does_not_win_on_its_last_frame_is_rejected() -> None:
    lost = {"version": "1.0.0", "frames": 3, "inputs": base64.b64encode(bytes(3)).decode()}
    late = {**won_run(5), "frames": 4}

    assert client.post("/highscores/comet_courier/runs", json=lost).status_code == 422
    assert "frame 5, not on frame 4" in client.post("/highscores/comet_courier/runs", json=late).json()["detail"]
    assert client.post("/highscores/comet_courier/runs", json={**won_run(5), "version": "0.9.0"}).status_code == 409


def test_a_cancelled_sign_in_keeps_the_claim_and_saves_nothing() -> None:
    claim = client.post("/highscores/comet_courier/runs", json=won_run(10)).json()
    state = parse_qs(urlparse(claim["sign_in"]).query)["state"][0]

    denied = {"error": "access_denied", "state": state}
    cancelled = client.get("/auth/discord/callback", params=denied, follow_redirects=False)

    assert cancelled.headers["location"] == f"{GAME_URL}/#highscore=cancelled"
    stream_outbox(COLLECTION)
    assert client.get("/highscores/comet_courier").json()["entries"] == []
    query = parse_qs(urlparse(claim["sign_in"]).query)
    assert (query["scope"], query["prompt"]) == (["identify"], ["none"])


def counted_plays(campaign: int, endless: int, won: int) -> list[dict[str, object]]:
    counted_at = datetime(2026, 11, 16, 12, 0, tzinfo=UTC)
    return [
        {
            "game": "comet_courier",
            "mode": mode,
            "window": window,
            "started": started,
            "won": won,
            "measured_at": counted_at,
            "computed_at": counted_at,
        }
        for mode, started, won in (("campaign", campaign, won), ("endless", endless, 0))
        for window in ("last_day", "last_week", "all_time")
    ]


def test_a_board_counts_the_human_plays_gold_holds_for_its_game() -> None:
    stream_outbox(COLLECTION)
    write(GAME_PLAYS, counted_plays(3, 2, 1))
    write(ITCH_PLAYS, counted_plays(5, 0, 2))
    lake.served_rows.clear()

    boards = {board["game"]: board for board in client.get("/highscores").json()}

    assert boards["comet_courier"]["plays"]["all_time"] == {"campaign": 3, "endless": 2, "won": 1}
    assert boards["comet_courier"]["plays"]["counted_at"] == "2026-11-16T12:00:00Z"
    assert boards["comet_courier"]["itch_plays"]["all_time"] == {"campaign": 5, "endless": 0, "won": 2}
    assert boards["blinkwisp"]["plays"] is None


def submitted(browser: TestClient, run: dict[str, object], address: str) -> int:
    return browser.post("/highscores/comet_courier/runs", json=run, headers={"X-Forwarded-For": address}).status_code


def test_submissions_are_counted_per_forwarded_client_and_only_once_they_pass_the_cheap_checks() -> None:
    behind_proxy = TestClient(ProxyHeadersMiddleware(app, trusted_hosts="testclient"), base_url=API)
    stale = {**won_run(5), "version": "0.9.0"}
    garbled = {**won_run(5), "inputs": "not base64!"}

    assert {submitted(behind_proxy, stale, "203.0.113.1") for _ in range(12)} == {409}
    assert {submitted(behind_proxy, garbled, "203.0.113.1") for _ in range(12)} == {422}
    assert {submitted(behind_proxy, won_run(5), "203.0.113.1") for _ in range(10)} == {200}
    assert submitted(behind_proxy, won_run(5), "203.0.113.1") == 429
    assert submitted(behind_proxy, won_run(5), "203.0.113.2") == 200


def test_all_clients_together_share_one_hourly_limit_of_replays(monkeypatch: pytest.MonkeyPatch) -> None:
    behind_proxy = TestClient(ProxyHeadersMiddleware(app, trusted_hosts="testclient"), base_url=API)
    monkeypatch.setattr(highscores, "ALL_SUBMISSIONS", highscores.parse("2/hour"))

    codes = [submitted(behind_proxy, won_run(5), f"203.0.113.{client}") for client in (1, 2, 3)]

    assert codes == [200, 200, 429]


def test_a_replay_beyond_three_waiting_ones_is_refused_as_busy(monkeypatch: pytest.MonkeyPatch) -> None:
    async def queue() -> list[str]:
        slot = replay.ReplaySlot(0, asyncio.Semaphore(1))
        held, done = asyncio.Event(), asyncio.Event()

        async def replay_once(name: str) -> str:
            async with slot.taken():
                if name == "first":
                    held.set()
                    await done.wait()
            return name

        first = asyncio.create_task(replay_once("first"))
        await held.wait()
        waiting = [asyncio.create_task(replay_once(f"waiting {index}")) for index in range(3)]
        await asyncio.sleep(0)
        with pytest.raises(replay.ReplayBusy):
            await replay_once("fourth")
        done.set()
        return await asyncio.gather(first, *waiting)

    assert asyncio.run(queue()) == ["first", "waiting 0", "waiting 1", "waiting 2"]

    async def busy(slug: str, run: object, inputs: bytes) -> object:
        raise replay.ReplayBusy

    monkeypatch.setattr(highscores, "verified_run", busy)
    refused = client.post("/highscores/comet_courier/runs", json=won_run(5))
    assert (refused.status_code, refused.headers["retry-after"]) == (503, "60")


def test_the_sign_in_is_bound_to_the_browser_that_won_the_run(published: respx.MockRouter) -> None:
    winner = TestClient(app, base_url=API)
    claim = winner.post("/highscores/comet_courier/runs", json=won_run(10))
    state = parse_qs(urlparse(claim.json()["sign_in"]).query)["state"][0]
    cookie = claim.headers["set-cookie"].lower()
    published.post(TOKEN_URL).mock(return_value=httpx.Response(200, json={"access_token": "token"}))
    published.get(USER_URL).mock(
        return_value=httpx.Response(200, json={"id": "9", "username": "x", "global_name": "X", "avatar": None})
    )
    callback = {"code": "code", "state": state}

    stranger = TestClient(app, base_url=API).get("/auth/discord/callback", params=callback, follow_redirects=False)
    saved = winner.get("/auth/discord/callback", params=callback, follow_redirects=False)

    assert all(part in cookie for part in ("httponly", "secure", "samesite=lax", "path=/auth/discord/callback"))
    assert stranger.headers["location"] == f"{GAMES_URL}/#highscore=expired"
    with Session(engine) as session:
        highscore = session.scalars(select(Highscore)).one()
        assert saved.headers["location"] == f"{GAME_URL}/#highscore=saved&place=1&run={run_key(highscore)}"
    assert CLAIM_COOKIE not in winner.cookies


def test_two_first_saves_of_one_player_at_once_keep_one_best(monkeypatch: pytest.MonkeyPatch) -> None:
    run = VerifiedRun(game="comet_courier", version="1.0.0", frames=3000, inputs=b"")
    with Session(engine) as session:
        first, _ = kept_best(session, run, "70", "Twin")
        kept_id = first.id
    looked_up = store.best_of
    misses = [True]

    def racing(session: Session, run: VerifiedRun, discord_id: str) -> Highscore | None:
        return None if misses and misses.pop() else looked_up(session, run, discord_id)

    monkeypatch.setattr(store, "best_of", racing)
    with Session(engine) as session:
        second, improved = kept_best(session, run.model_copy(update={"frames": 2900}), "70", "Twin")
        assert (second.id, second.frames, improved) == (kept_id, 2900, True)


def test_a_claim_another_callback_took_meanwhile_is_reported_as_expired(
    monkeypatch: pytest.MonkeyPatch, published: respx.MockRouter
) -> None:
    signed_up = players_router.signed_up

    def taken_meanwhile(session: Session, discord: DiscordPlayer) -> Player:
        backend.claims.clear()
        return signed_up(session, discord)

    monkeypatch.setattr(players_router, "signed_up", taken_meanwhile)

    assert signed_in(published, 3000, "71", "Double") == f"{GAMES_URL}/#highscore=expired"
