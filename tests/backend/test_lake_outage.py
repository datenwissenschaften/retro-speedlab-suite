import asyncio
from collections.abc import Iterator

import httpx
import pytest
from deltalake import DeltaTable
from fastapi.testclient import TestClient
from loguru import logger
from pytest_bdd import given, parsers, scenarios, then, when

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
TABLE = CONTENT_RANKING.full_name


def unreachable(uri: str, storage_options: dict[str, str]) -> DeltaTable:
    raise OSError("Kernel error -> Generic S3 error")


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


@given("the promotion dimensions were read while the lake was up")
def read_before(answers: list[httpx.Response]) -> None:
    answers.append(client.get(DIMENSIONS))


@when("the lake can be reached again")
def lake_up(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(lake, "DeltaTable", DeltaTable)


@when("a visitor asks for the promotion dimensions")
def ask(answers: list[httpx.Response], logged: list[tuple[str, str]]) -> None:
    answers.append(client.get(DIMENSIONS))


@when(parsers.parse("a visitor asks for the promotion dimensions {count:d} times"))
def ask_again(answers: list[httpx.Response], logged: list[tuple[str, str]], count: int) -> None:
    answers.extend(client.get(DIMENSIONS) for _ in range(count))


@when(parsers.parse("the stream narration reads the lake on {polls:d} polls"), target_fixture="reads")
def narrate(monkeypatch: pytest.MonkeyPatch, polls: int) -> int:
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


@then("that endpoint answers 503 and names the table")
def unavailable(answers: list[httpx.Response]) -> None:
    assert answers[-1].status_code == 503
    assert TABLE in answers[-1].json()["detail"]


@then("the health check still answers")
def healthy() -> None:
    assert client.get("/health").status_code == 200


@then("that endpoint answers with what it last read")
def stale(answers: list[httpx.Response]) -> None:
    assert answers[-1].status_code == 200
    assert answers[-1].json() == answers[0].json()


@then("the outage is logged as an error once")
def reported_once(logged: list[tuple[str, str]]) -> None:
    assert [level for level, line in logged if TABLE in line and level == "ERROR"] == ["ERROR"]


@then("its end is logged once")
def recovery_logged(logged: list[tuple[str, str]]) -> None:
    assert len([line for level, line in logged if TABLE in line and level == "INFO"]) == 1


@then("the narration is still running after both polls")
def still_running(reads: int) -> None:
    assert reads == 2
