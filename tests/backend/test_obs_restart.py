from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient
from loguru import logger
from pytest_bdd import parsers, scenarios, then, when

from retrospeedlab.backend.config import STREAM_API_KEY
from retrospeedlab.backend.main import app

scenarios("features/obs_restart.feature")

client = TestClient(app)


@pytest.fixture
def logged() -> Iterator[list[str]]:
    lines: list[str] = []
    sink = logger.add(lambda message: lines.append(message.record["message"]), level="INFO")
    yield lines
    logger.remove(sink)


def report(key: str, action: str, level: int) -> httpx.Response:
    return client.post("/live/obs", json={"action": action, "level": level}, headers={"X-API-Key": key})


@when(parsers.parse('the overlay reports "{action}" with OBS control level {level:d}'), target_fixture="reported")
def overlay_reports(logged: list[str], action: str, level: int) -> httpx.Response:
    return report(STREAM_API_KEY, action, level)


@when(
    parsers.parse('someone without the stream key reports "{action}" with OBS control level {level:d}'),
    target_fixture="reported",
)
def stranger_reports(action: str, level: int) -> httpx.Response:
    return report("guess", action, level)


@then(parsers.parse('the backend logs "{line}"'))
def backend_logs(reported: httpx.Response, logged: list[str], line: str) -> None:
    assert reported.status_code == 204
    assert line in logged


@then("they are turned away")
def turned_away(reported: httpx.Response) -> None:
    assert reported.status_code == 401


@then("the report is refused")
def refused(reported: httpx.Response) -> None:
    assert reported.status_code == 422
