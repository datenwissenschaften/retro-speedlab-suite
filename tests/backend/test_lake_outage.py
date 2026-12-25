import asyncio
import time
from collections.abc import Iterator

import httpx
import pytest
from deltalake import DeltaTable
from fastapi.testclient import TestClient
from loguru import logger
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.backend.engagement.shipped import ship_winners
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import CONTENT_RANKING
from retrospeedlab.backend.live.store import LiveStore
from retrospeedlab.backend.main import app
from retrospeedlab.backend.narration import watcher
from retrospeedlab.backend.narration.moment import Moment

from .moments import IDLE, moment

scenarios("features/lake_outage.feature")

client = TestClient(app)
DIMENSIONS = "/lakehouse/promotion/dimensions"
HANG_SECONDS = 0.5
TICK_SECONDS = 0.05


def unreachable(uri: str, storage_options: dict[str, str]) -> DeltaTable:
    raise OSError("Kernel error -> Generic S3 error")


def hanging(uri: str, storage_options: dict[str, str]) -> DeltaTable:
    time.sleep(HANG_SECONDS)
    return unreachable(uri, storage_options)


@pytest.fixture
def logged() -> Iterator[list[tuple[str, str]]]:
    lines: list[tuple[str, str]] = []
    sink = logger.add(lambda message: lines.append((message.record["level"].name, message.record["message"])))
    yield lines
    logger.remove(sink)


@pytest.fixture
def answers() -> list[httpx.Response]:
    return []


@given("the lake cannot be reached")
def lake_down(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(lake, "DeltaTable", unreachable)
    # the outage outlasts the cache
    lake.served_rows.clear()


@given("the lake hangs before it fails")
def lake_hangs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(lake, "DeltaTable", hanging)
    lake.served_rows.clear()


@given("the promotion dimensions were read while the lake was up")
def read_before(answers: list[httpx.Response]) -> None:
    answers.append(client.get(DIMENSIONS))


@when("a visitor asks for the promotion dimensions")
def ask(answers: list[httpx.Response]) -> None:
    answers.append(client.get(DIMENSIONS))


@when(parsers.parse("the stream narration reads the lake on {polls:d} polls"), target_fixture="reads")
def narrate(monkeypatch: pytest.MonkeyPatch, logged: list[tuple[str, str]], polls: int) -> int:
    reads: list[int] = []

    async def observe(previous: Moment | None, current: Moment, kind: str | None) -> None:
        if len(reads) == polls:
            raise asyncio.CancelledError
        reads.append(len(reads))
        lake.rows(CONTENT_RANKING)

    monkeypatch.setattr(watcher, "POLL_SECONDS", 0)
    monkeypatch.setattr(watcher, "live_moment", lambda store: moment(1, 10.0, None, IDLE))
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(watcher.watch(LiveStore.__new__(LiveStore), [observe]))
    return len(reads)


@when("the backend checks the experiment winners", target_fixture="ticks")
def check_winners() -> int:
    async def tell(text: str) -> None:
        raise AssertionError(f"nothing ships while the lake is down, yet it said {text}")

    async def ticking() -> int:
        checking = asyncio.create_task(ship_winners(tell))
        ticks = 0
        while not checking.done():
            ticks += 1
            await asyncio.sleep(TICK_SECONDS)
        await checking
        return ticks

    return asyncio.run(ticking())


@then("that endpoint answers 503 and asks to retry later")
def unavailable(answers: list[httpx.Response]) -> None:
    assert answers[-1].status_code == 503
    assert int(answers[-1].headers["Retry-After"]) > 0


@then("the health check still answers")
def healthy() -> None:
    assert client.get("/health").status_code == 200


@then("that endpoint answers with what it last read")
def stale(answers: list[httpx.Response]) -> None:
    assert answers[-1].status_code == 200
    assert answers[-1].json() == answers[0].json()


@then("the narration is still running after both polls")
def still_running(reads: int) -> None:
    assert reads == 2


@then("no error is logged")
def quiet(logged: list[tuple[str, str]]) -> None:
    assert [line for level, line in logged if level == "ERROR"] == []


@then("the API kept answering during the read")
def kept_answering(ticks: int) -> None:
    assert ticks > HANG_SECONDS / TICK_SECONDS / 2
