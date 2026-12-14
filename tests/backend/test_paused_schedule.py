from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy.orm import Session

from retrospeedlab.backend.config import UPLOAD_API_KEY
from retrospeedlab.backend.games import collection
from retrospeedlab.backend.main import app
from retrospeedlab.backend.rotation import router as rotation
from retrospeedlab.backend.rotation.model import Schedule, ScheduledTurn
from retrospeedlab.backend.tech_stack.collection import CollectionFile
from retrospeedlab.backend.tech_stack.model import CollectionGame

scenarios("features/paused_schedule.feature")

client = TestClient(app)
NOW = datetime(2026, 12, 14, 12, tzinfo=UTC)
TURN = timedelta(hours=2)
COMET = CollectionGame(
    number=1,
    slug="comet_courier",
    title="Comet Courier",
    version="1.0.0",
    released=date(2026, 11, 14),
    genre="Shooter",
    pitch="A.",
)


@given("the runner published its schedule")
def published(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rotation, "utc_now", lambda: NOW)
    monkeypatch.setattr(collection, "COLLECTION", CollectionFile(title="RetroSpeedLab24", games=[COMET]))
    turn = ScheduledTurn(starts_at=NOW, ends_at=NOW + TURN, best_runs=False, games=[COMET.slug])
    schedule = Schedule(turns=[turn]).model_dump(mode="json")
    response = client.put("/rotation", json=schedule, headers={"x-api-key": UPLOAD_API_KEY})
    assert response.status_code == 204


@when(parsers.re(r"the runner last reported (?P<minutes>\d+) minutes? ago"), target_fixture="schedule")
def reported(monkeypatch: pytest.MonkeyPatch, minutes: str) -> httpx.Response:
    def reported_at(session: Session, live: datetime) -> datetime:
        return NOW - timedelta(minutes=int(minutes))

    monkeypatch.setattr(rotation, "latest_report", reported_at)
    return client.get("/rotation")


@then("the stream schedule lists the upcoming shows")
def lists_shows(schedule: httpx.Response) -> None:
    assert [show["games"][0]["slug"] for show in schedule.json()["shows"]] == [COMET.slug]


@then("the stream schedule lists no shows")
def lists_none(schedule: httpx.Response) -> None:
    assert schedule.json()["shows"] == []


@then("the search is not paused")
def not_paused(schedule: httpx.Response) -> None:
    assert schedule.json()["paused"] is False


@then("the search is paused")
def search_paused(schedule: httpx.Response) -> None:
    assert schedule.json()["paused"] is True
