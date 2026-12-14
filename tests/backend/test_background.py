import asyncio
import gzip
import hashlib
import json
from collections.abc import Coroutine
from pathlib import Path

import pytest
from loguru import logger
from sqlalchemy.exc import OperationalError

from retrospeedlab.backend import main
from retrospeedlab.backend.live import store as live_store
from retrospeedlab.backend.live.store import SNAPSHOT, LiveStore
from retrospeedlab.backend.live.video import VideoFile
from retrospeedlab.backend.narration import watcher
from retrospeedlab.backend.narration.moment import Moment

from .moments import IDLE, moment


async def broken() -> None:
    raise RuntimeError("the relay is gone")


async def forever() -> None:
    await asyncio.Event().wait()


def stopped(monkeypatch: pytest.MonkeyPatch, run: Coroutine[None, None, None]) -> tuple[list[int], list[str]]:
    exits: list[int] = []
    errors: list[str] = []
    monkeypatch.setattr(main.os, "_exit", exits.append)
    handler = logger.add(lambda message: errors.append(str(message)), level="ERROR")

    async def lifespan() -> None:
        task = main.started(run)
        await asyncio.sleep(0)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await asyncio.sleep(0)

    try:
        asyncio.run(lifespan())
    finally:
        logger.remove(handler)
    return exits, errors


def test_a_crashed_background_loop_is_reported_and_stops_the_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    exits, errors = stopped(monkeypatch, broken())

    assert exits == [1]
    assert "broken" in errors[0] and "the relay is gone" in errors[0]


def test_a_background_loop_cancelled_at_shutdown_stops_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    assert stopped(monkeypatch, forever()) == ([], [])


def test_a_database_error_of_an_observer_is_logged_and_the_narration_goes_on(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    async def observe(previous: Moment | None, current: Moment, kind: str | None) -> None:
        seen.append(current.slug)
        if len(seen) == 1:
            raise OperationalError("SELECT 1", {}, Exception("the database restarts"))
        raise asyncio.CancelledError

    monkeypatch.setattr(watcher, "POLL_SECONDS", 0)
    monkeypatch.setattr(watcher, "live_moment", lambda store: moment(1, 10.0, None, IDLE))
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(watcher.watch(LiveStore.__new__(LiveStore), [observe]))

    assert len(seen) == 2


def test_an_unreadable_lake_of_an_observer_is_logged_and_the_narration_goes_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []

    async def observe(previous: Moment | None, current: Moment, kind: str | None) -> None:
        seen.append(current.slug)
        if len(seen) == 1:
            raise OSError("Kernel error -> Generic S3 error: 502 Bad Gateway")
        raise asyncio.CancelledError

    monkeypatch.setattr(watcher, "POLL_SECONDS", 0)
    monkeypatch.setattr(watcher, "live_moment", lambda store: moment(1, 10.0, None, IDLE))
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(watcher.watch(LiveStore.__new__(LiveStore), [observe]))

    assert len(seen) == 2


def test_the_snapshot_is_parsed_once_when_it_is_saved(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    store = LiveStore(tmp_path)
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": {"speedrun": {"won": True}}}).encode()))
    monkeypatch.setattr(live_store.gzip, "decompress", broken_decompress)

    assert store.metadata() == {"speedrun": {"won": True}}


def broken_decompress(data: bytes) -> bytes:
    raise AssertionError("the snapshot was parsed again")


def test_a_saved_video_is_versioned_by_the_sha256_of_its_file(tmp_path: Path) -> None:
    video = VideoFile(tmp_path, "movie.mp4")
    video.save_part(0, b"part one ", False)
    video.save_part(1, b"part two", True)

    assert video.version == hashlib.sha256(b"part one part two").hexdigest()[:12]
