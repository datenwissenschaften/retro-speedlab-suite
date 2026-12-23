import asyncio
import gzip
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from retrospeedlab.backend.config import DATABASE_URL
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.games.runs import GameRun
from retrospeedlab.backend.live.store import SNAPSHOT, LiveStore
from retrospeedlab.backend.stall import watchdog
from retrospeedlab.backend.stall.watchdog import StallWatch

from .moments import IDLE, speedrun_metadata

FOUND = datetime(2026, 11, 5, 0, 0, tzinfo=UTC)
STUCK = {"state": "Level8", "since": "2026-11-05T00:00:00Z", "searches": 12}
STALLED = "The search has found nothing new for over 6 hours; stuck in Level 8 after 12 searches."


def publish(store: LiveStore, progressed: datetime, updated: datetime, game: str = "pixel-pilgrim") -> None:
    metadata = speedrun_metadata(7, 74.76, STUCK, IDLE)
    metadata["speedrun"]["game"]["id"] = game
    metadata["speedrun"]["updated_at"] = updated.isoformat()
    metadata["speedrun"]["events"] = [
        {"at": progressed.isoformat(), "kind": "found", "state": "Level8", "frames": 900},
        {"at": (progressed + timedelta(hours=1)).isoformat(), "kind": "stuck", "state": "Level8", "frames": None},
    ]
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": metadata}).encode()))


def test_a_stall_is_raised_once_and_again_after_progress_resumes(tmp_path: Path, errors: list[str]) -> None:
    store = LiveStore(tmp_path)
    watch = StallWatch(store, FOUND)
    later = FOUND + timedelta(hours=6, minutes=30)

    publish(store, FOUND, FOUND + timedelta(hours=5))
    asyncio.run(watch.check(FOUND + timedelta(hours=5)))
    publish(store, FOUND, later)
    asyncio.run(watch.check(later))
    asyncio.run(watch.check(later))
    publish(store, later, later)
    asyncio.run(watch.check(later))
    publish(store, later, later + timedelta(hours=7))
    asyncio.run(watch.check(later + timedelta(hours=7)))

    assert errors == [STALLED, STALLED]


def test_the_published_progress_time_counts_when_only_stuck_events_are_left(tmp_path: Path, errors: list[str]) -> None:
    store = LiveStore(tmp_path)
    now = FOUND + timedelta(hours=26)
    metadata = speedrun_metadata(7, 74.76, STUCK, IDLE)
    metadata["speedrun"]["updated_at"] = now.isoformat()
    metadata["speedrun"]["progressed"] = FOUND.isoformat()
    metadata["speedrun"]["events"] = [
        {"at": (now - timedelta(minutes=12 * index)).isoformat(), "kind": "stuck", "state": "Level8", "frames": None}
        for index in range(20)
    ]
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": metadata}).encode()))

    asyncio.run(StallWatch(store, FOUND).check(now))

    assert errors == [STALLED]


def test_hours_off_turn_do_not_count_as_a_stall_of_the_game_that_comes_on(tmp_path: Path, errors: list[str]) -> None:
    store = LiveStore(tmp_path)
    watch = StallWatch(store, FOUND)
    on = FOUND + timedelta(hours=38)

    publish(store, on - timedelta(hours=1), on - timedelta(minutes=1))
    asyncio.run(watch.check(on - timedelta(minutes=1)))
    publish(store, FOUND, on, "saltskid")
    asyncio.run(watch.check(on))
    publish(store, FOUND, on + timedelta(hours=5), "saltskid")
    asyncio.run(watch.check(on + timedelta(hours=5)))
    publish(store, FOUND, on + timedelta(hours=6, minutes=30), "saltskid")
    asyncio.run(watch.check(on + timedelta(hours=6, minutes=30)))

    assert errors == [STALLED]


def test_a_won_run_that_stops_getting_faster_is_no_stall(tmp_path: Path) -> None:
    store = LiveStore(tmp_path)
    now = FOUND + timedelta(hours=26)
    metadata = speedrun_metadata(7, 74.76, None, IDLE)
    metadata["speedrun"]["won"] = True
    metadata["speedrun"]["updated_at"] = now.isoformat()
    metadata["speedrun"]["progressed"] = FOUND.isoformat()
    metadata["speedrun"]["events"] = []
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": metadata}).encode()))

    assert StallWatch(store, FOUND).active(now) == {}


def test_a_search_that_stops_reporting_is_paused_not_down(tmp_path: Path, errors: list[str]) -> None:
    # Kamado is often off and the search paused; the runner_silent alert covers a silent runner and clears itself
    store = LiveStore(tmp_path)
    publish(store, FOUND, FOUND)

    for silent in (timedelta(minutes=20), timedelta(hours=9)):
        asyncio.run(StallWatch(store, FOUND).check(FOUND + silent))
    asyncio.run(StallWatch(LiveStore(tmp_path / "empty"), FOUND).check(FOUND + timedelta(hours=1)))

    assert errors == []


def test_a_snapshot_without_the_run_yet_raises_no_alarm(tmp_path: Path, errors: list[str]) -> None:
    store = LiveStore(tmp_path)
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": {}}).encode()))

    asyncio.run(StallWatch(store, FOUND - timedelta(hours=1)).check(FOUND))

    assert errors == []


def test_one_stall_logs_the_same_line_however_long_it_lasts(tmp_path: Path, errors: list[str]) -> None:
    store = LiveStore(tmp_path)

    for restarted in (timedelta(hours=7), timedelta(hours=9)):
        publish(store, FOUND, FOUND + restarted)
        asyncio.run(StallWatch(store, FOUND).check(FOUND + restarted))

    assert set(errors) == {STALLED}


def test_a_silent_live_run_is_no_outage_while_a_game_still_reports(tmp_path: Path) -> None:
    store = LiveStore(tmp_path)
    now = FOUND + timedelta(hours=1)
    publish(store, now - timedelta(minutes=5), now - timedelta(minutes=40))
    with Session(engine) as session:
        session.add(GameRun(game="blinkwisp", reported={"updated_at": (now - timedelta(minutes=1)).isoformat()}))
        session.commit()
    assert StallWatch(store, FOUND).active(now) == {}


async def checked_while_the_pool_is_full(watch: StallWatch, now: datetime) -> None:
    held = watchdog.engine.connect()
    asyncio.get_running_loop().call_later(0.2, held.close)
    await watch.check(now)


def test_the_stall_watch_waits_for_a_free_connection_without_stopping_the_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, errors: list[str]
) -> None:
    monkeypatch.setattr(watchdog, "engine", create_engine(DATABASE_URL, pool_size=1, max_overflow=0, pool_timeout=2))
    store = LiveStore(tmp_path)
    now = FOUND + timedelta(hours=6, minutes=30)
    publish(store, FOUND, now)

    asyncio.run(checked_while_the_pool_is_full(StallWatch(store, FOUND), now))

    assert errors == [STALLED]
