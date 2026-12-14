import asyncio
import gzip
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx
from loguru import logger
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from retrospeedlab.backend.config import DATABASE_URL
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.games.runs import GameRun
from retrospeedlab.backend.live.store import SNAPSHOT, LiveStore
from retrospeedlab.backend.narration.openrouter import COMPLETIONS_URL
from retrospeedlab.backend.stall import watchdog
from retrospeedlab.backend.stall.watchdog import StallWatch

from .moments import IDLE, speedrun_metadata

SETTINGS = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
FOUND = datetime(2026, 11, 5, 0, 0, tzinfo=UTC)
OPENROUTER = {"api_key": "key", "model": "anthropic/claude-haiku-5.5"}
STUCK = {"state": "Level8", "since": "2026-11-05T00:00:00Z", "searches": 12}


def publish(store: LiveStore, progressed: datetime, updated: datetime, game: str = "pixel-pilgrim") -> None:
    metadata = speedrun_metadata(7, 74.76, STUCK, IDLE)
    metadata["speedrun"]["game"]["id"] = game
    metadata["speedrun"]["updated_at"] = updated.isoformat()
    metadata["speedrun"]["events"] = [
        {"at": progressed.isoformat(), "kind": "found", "state": "Level8", "frames": 900},
        {"at": (progressed + timedelta(hours=1)).isoformat(), "kind": "stuck", "state": "Level8", "frames": None},
    ]
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": metadata}).encode()))


def texts(route: respx.Route) -> list[str]:
    return [json.loads(call.request.content)["content"] for call in route.calls]


@respx.mock
def test_a_stall_is_posted_once_and_again_after_progress_resumes(tmp_path: Path) -> None:
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
    store = LiveStore(tmp_path)
    watch = StallWatch(store, SETTINGS, None, FOUND)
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

    assert texts(posted) == [
        "⚠️ The search has found nothing new for over 6 hours; stuck in Level 8 after 12 searches.",
        "⚠️ The search has found nothing new for over 6 hours; stuck in Level 8 after 12 searches.",
    ]
    assert json.loads(posted.calls[0].request.content)["allowed_mentions"] == {"parse": []}


@respx.mock
def test_the_published_progress_time_counts_when_only_stuck_events_are_left(tmp_path: Path) -> None:
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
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

    asyncio.run(StallWatch(store, SETTINGS, None, FOUND).check(now))

    assert texts(posted) == ["⚠️ The search has found nothing new for over 6 hours; stuck in Level 8 after 12 searches."]


@respx.mock
def test_hours_off_turn_do_not_count_as_a_stall_of_the_game_that_comes_on(tmp_path: Path) -> None:
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
    store = LiveStore(tmp_path)
    watch = StallWatch(store, SETTINGS, None, FOUND)
    on = FOUND + timedelta(hours=38)

    publish(store, on - timedelta(hours=1), on - timedelta(minutes=1))
    asyncio.run(watch.check(on - timedelta(minutes=1)))
    publish(store, FOUND, on, "saltskid")
    asyncio.run(watch.check(on))
    publish(store, FOUND, on + timedelta(hours=5), "saltskid")
    asyncio.run(watch.check(on + timedelta(hours=5)))
    publish(store, FOUND, on + timedelta(hours=6, minutes=30), "saltskid")
    asyncio.run(watch.check(on + timedelta(hours=6, minutes=30)))

    assert texts(posted) == ["⚠️ The search has found nothing new for over 6 hours; stuck in Level 8 after 12 searches."]


def test_a_won_run_that_stops_getting_faster_is_no_stall(tmp_path: Path) -> None:
    store = LiveStore(tmp_path)
    now = FOUND + timedelta(hours=26)
    metadata = speedrun_metadata(7, 74.76, None, IDLE)
    metadata["speedrun"]["won"] = True
    metadata["speedrun"]["updated_at"] = now.isoformat()
    metadata["speedrun"]["progressed"] = FOUND.isoformat()
    metadata["speedrun"]["events"] = []
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": metadata}).encode()))

    assert StallWatch(store, SETTINGS, None, FOUND).active(now) == {}


@respx.mock
def test_a_snapshot_that_stops_updating_means_the_search_is_down(tmp_path: Path) -> None:
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
    store = LiveStore(tmp_path)
    watch = StallWatch(store, SETTINGS, None, FOUND)

    publish(store, FOUND, FOUND)
    asyncio.run(watch.check(FOUND + timedelta(minutes=20)))
    asyncio.run(watch.check(FOUND + timedelta(minutes=40)))

    assert texts(posted) == ["⚠️ The search has not reported for over 15 minutes; it looks down."]


@respx.mock
def test_a_search_that_never_reports_after_a_start_means_it_is_down(tmp_path: Path) -> None:
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
    watch = StallWatch(LiveStore(tmp_path), SETTINGS, None, FOUND)

    asyncio.run(watch.check(FOUND + timedelta(minutes=10)))
    asyncio.run(watch.check(FOUND + timedelta(minutes=20)))
    asyncio.run(watch.check(FOUND + timedelta(minutes=40)))

    assert texts(posted) == ["⚠️ The search has not reported for over 15 minutes; it looks down."]


@respx.mock
def test_a_snapshot_without_the_run_yet_raises_no_alarm(tmp_path: Path) -> None:
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
    store = LiveStore(tmp_path)
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": {}}).encode()))

    asyncio.run(StallWatch(store, SETTINGS, None, FOUND - timedelta(hours=1)).check(FOUND))

    assert not posted.called


def completed(text: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": text}}]})


@respx.mock
def test_the_model_words_the_alert_from_the_facts(tmp_path: Path) -> None:
    alert = "The search has found nothing new for 6 hours and is stuck in Level 8 after 12 searches of it."
    completion = respx.post(COMPLETIONS_URL).mock(return_value=completed(alert))
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
    store = LiveStore(tmp_path)
    now = FOUND + timedelta(hours=6, minutes=30)
    publish(store, FOUND, now)

    asyncio.run(StallWatch(store, SETTINGS, OPENROUTER, FOUND).check(now))

    assert texts(posted) == [f"⚠️ {alert}"]
    assert "stuck in Level 8 and has searched that spot 12 times" in completion.calls[0].request.content.decode()


@respx.mock
def test_an_alert_the_model_cannot_write_goes_out_in_the_fixed_words(tmp_path: Path) -> None:
    respx.post(COMPLETIONS_URL).mock(return_value=completed("The search has been down for 3 hours."))
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
    errors: list[str] = []
    sink = logger.add(lambda message: errors.append(message.record["message"]), level="ERROR")
    store = LiveStore(tmp_path)
    publish(store, FOUND, FOUND)

    asyncio.run(StallWatch(store, SETTINGS, OPENROUTER, FOUND).check(FOUND + timedelta(minutes=20)))
    logger.remove(sink)

    assert texts(posted) == ["⚠️ The search has not reported for over 15 minutes; it looks down."]
    assert errors == ["The search has not reported for over 15 minutes; it looks down."]


def test_one_outage_logs_the_same_line_however_long_it_lasts(tmp_path: Path) -> None:
    errors: list[str] = []
    sink = logger.add(lambda message: errors.append(message.record["message"]), level="ERROR")
    store = LiveStore(tmp_path)
    publish(store, FOUND, FOUND)

    for restarted in (timedelta(minutes=20), timedelta(minutes=243), timedelta(minutes=246)):
        asyncio.run(StallWatch(store, None, None, FOUND).check(FOUND + restarted))
    logger.remove(sink)

    assert set(errors) == {"The search has not reported for over 15 minutes; it looks down."}


def test_a_silent_live_run_is_no_outage_while_a_game_still_reports(tmp_path: Path) -> None:
    store = LiveStore(tmp_path)
    now = FOUND + timedelta(hours=1)
    publish(store, now - timedelta(minutes=5), now - timedelta(minutes=40))
    with Session(engine) as session:
        session.add(GameRun(game="blinkwisp", reported={"updated_at": (now - timedelta(minutes=1)).isoformat()}))
        session.commit()
    assert StallWatch(store, SETTINGS, None, FOUND).active(now) == {}


async def checked_while_the_pool_is_full(watch: StallWatch, now: datetime) -> None:
    held = watchdog.engine.connect()
    asyncio.get_running_loop().call_later(0.2, held.close)
    await watch.check(now)


@respx.mock
def test_the_stall_watch_waits_for_a_free_connection_without_stopping_the_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
    monkeypatch.setattr(watchdog, "engine", create_engine(DATABASE_URL, pool_size=1, max_overflow=0, pool_timeout=2))
    store = LiveStore(tmp_path)
    now = FOUND + timedelta(hours=6, minutes=30)
    publish(store, FOUND, now)

    asyncio.run(checked_while_the_pool_is_full(StallWatch(store, SETTINGS, None, FOUND), now))

    assert len(posted.calls) == 1
