import asyncio
import base64
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
import respx
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.highscores import replay
from retrospeedlab.backend.highscores.discord_login import TOKEN_URL, USER_URL
from retrospeedlab.backend.highscores.model import Highscore, LevelRun
from retrospeedlab.backend.lakehouse.outbox import LakeEvent
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.sources import import_root
from retrospeedlab.search.speedrun import level_clock
from retrospeedlab.topics import LEVEL_RUNS

from .test_highscores import FAKE_ENGINE, published_games, won_run
from .test_players import DISCORD_ID, GAMES, SAME_SITE, browser, signed_in

LEVELS = "/highscores/comet_courier/levels"
FROM_GAMES = {"Origin": GAMES}
NEXT_LEVEL = b"\x01"
FAKE_LEVEL_CLOCK = """import json
import sys

inputs = sys.stdin.buffer.read()
won_at = len(inputs) if inputs.endswith(b"\\x80") else None
levels = [[0, 0]] + [[frame, level] for level, frame in enumerate(
    [frame for frame, pressed in enumerate(inputs, 1) if pressed == 1], 1
)]
sys.stdout.write(json.dumps({"cartridge": sys.argv[1], "version": "1.0.0", "levels": levels, "won_at": won_at}))
"""


@pytest.fixture(autouse=True)
def published(monkeypatch: pytest.MonkeyPatch) -> Iterator[respx.MockRouter]:
    with Session(engine) as session:
        session.execute(delete(LevelRun))
        session.execute(delete(LakeEvent).where(LakeEvent.topic == LEVEL_RUNS))
        session.commit()
    with published_games() as mock:
        (replay.SOURCES / FAKE_ENGINE / "level_clock.py").write_text(FAKE_LEVEL_CLOCK, encoding="utf-8")
        monkeypatch.setattr(replay, "LEVEL_CLOCK", f"{FAKE_ENGINE}.level_clock")
        monkeypatch.setattr(replay, "COLLECTION", replay.SOURCES)
        mock.post(TOKEN_URL).mock(return_value=httpx.Response(200, json={"access_token": "token"}))
        user = {"id": DISCORD_ID, "username": "ada", "global_name": "Ada", "avatar": None}
        mock.get(USER_URL).mock(return_value=httpx.Response(200, json=user))
        yield mock


def lost_run(levels: int, frames: int) -> dict[str, object]:
    inputs = (NEXT_LEVEL * levels).ljust(frames, b"\x00")
    return {"version": "1.0.0", "frames": frames, "inputs": base64.b64encode(inputs).decode()}


def test_a_signed_in_players_lost_run_keeps_the_furthest_level_it_reached() -> None:
    player, _ = signed_in(f"{GAMES}/")

    reached = [player.post(LEVELS, json=lost_run(levels, 20), headers=FROM_GAMES).json() for levels in (2, 1, 3)]

    assert reached == [
        {"outcome": "saved", "level": 2},
        {"outcome": "kept", "level": 2},
        {"outcome": "saved", "level": 3},
    ]
    with Session(engine) as session:
        kept = session.execute(select(LevelRun.discord_id, LevelRun.name, LevelRun.level, LevelRun.frames)).all()
        assert kept == [(DISCORD_ID, "Anonymous", 3, 20)]
        assert session.scalars(select(Highscore).where(Highscore.discord_id == DISCORD_ID)).all() == []


def published_levels() -> list[tuple[str, int]]:
    with Session(engine) as session:
        events = session.scalars(select(LakeEvent).where(LakeEvent.topic == LEVEL_RUNS).order_by(LakeEvent.id))
        return [(event.payload["name"], event.payload["level"]) for event in events]


def test_a_saved_level_reaches_the_lake_under_the_name_the_player_shows() -> None:
    player, _ = signed_in(f"{GAMES}/")
    player.post(LEVELS, json=lost_run(2, 20), headers=FROM_GAMES)

    player.put("/players/me", json={"show_name": True, "analytics": False}, headers=SAME_SITE)
    player.delete("/players/me", headers=SAME_SITE)

    assert published_levels() == [("Anonymous", 2), ("Ada", 2), ("Anonymous", 2)]
    with Session(engine) as session:
        assert session.scalars(select(LevelRun.discord_id)).one() != DISCORD_ID


def test_a_lost_run_is_refused_signed_out_won_or_for_another_version() -> None:
    player, _ = signed_in(f"{GAMES}/")

    assert browser().post(LEVELS, json=lost_run(1, 10), headers=FROM_GAMES).status_code == 401
    won = player.post(LEVELS, json=won_run(10), headers=FROM_GAMES)
    assert (won.status_code, won.json()["detail"]) == (422, "The replay wins on frame 10; save it as a won run")
    assert player.post(LEVELS, json={**lost_run(1, 10), "version": "0.9.0"}, headers=FROM_GAMES).status_code == 409
    assert player.post(LEVELS, json={**lost_run(1, 10), "frames": 11}, headers=FROM_GAMES).status_code == 422


def test_the_sandbox_clocks_a_real_game_from_the_games_collection(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(replay, "SOURCES", import_root(GAMES_COLLECTION))
    monkeypatch.setattr(replay, "COLLECTION", GAMES_COLLECTION)
    monkeypatch.setattr(replay, "LEVEL_CLOCK", level_clock.__name__)
    cartridge = cartridge_name(GAMES_COLLECTION, "comet_courier")

    clock = asyncio.run(replay.clocked(cartridge, tmp_path, bytes(60)))

    assert (clock.cartridge, clock.levels, clock.won_at) == (cartridge, [(0, 0)], None)
