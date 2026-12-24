from collections.abc import Iterator

import httpx
import pytest
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_bdd import parsers, scenarios, then, when
from respx import MockRouter

from retrospeedlab.backend.alerts.bugsink import BugsinkAlerts
from retrospeedlab.backend.kuma.router import kuma_router
from retrospeedlab.uptime import monitor_name

scenarios("features/kuma_alerts.feature")

TOKEN = "kuma-token"
API = "https://bugs.example.com/api"
app = FastAPI()
app.include_router(kuma_router(TOKEN, BugsinkAlerts(API, "token", "https://alerts-key@bugs.example.com/12")))
client = TestClient(app)


def beat(status: int, name: str, url: str | None = None) -> dict[str, object]:
    monitor = {"name": name} if url is None else {"name": name, "url": url}
    return {"heartbeat": {"status": status, "msg": "timeout", "time": "2026-11-25 10:00:00"}, "monitor": monitor}


def deliver(body: dict[str, object], token: str) -> httpx.Response:
    return client.post("/kuma/webhook", params={"token": token}, json=body)


@respx.mock
def test_a_down_monitor_is_one_bugsink_issue_per_monitor() -> None:
    stored = respx.post(f"{API}/12/store/").mock(return_value=httpx.Response(200, json={}))
    assert deliver(beat(0, "Backup nightly"), TOKEN).status_code == 204
    event = stored.calls.last.request.read().decode()
    assert "kuma_alert" in event
    assert "Backup nightly" in event
    assert "timeout" in event


@respx.mock
def test_an_up_heartbeat_resolves_the_monitors_issue() -> None:
    issue = {"id": "k1", "transaction": "kuma_alert:Website", "is_resolved": False}
    respx.get(f"{API}/issues/", params={"project": "12"}).mock(
        return_value=httpx.Response(200, json={"results": [issue], "next": None})
    )
    resolved = respx.post(f"{API}/issues/k1/resolve/").mock(return_value=httpx.Response(200, json={}))
    assert deliver(beat(1, "Website"), TOKEN).status_code == 204
    assert resolved.called


@respx.mock
def test_a_wrong_token_and_a_message_without_a_heartbeat_do_nothing() -> None:
    stored = respx.post(f"{API}/12/store/")
    assert deliver(beat(0, "Website"), "wrong").status_code == 401
    assert deliver({"msg": "Testing"}, TOKEN).status_code == 204
    assert not stored.called


@pytest.fixture
def bugsink() -> Iterator[MockRouter]:
    with respx.mock(assert_all_called=False) as router:
        router.post(f"{API}/12/store/").mock(return_value=httpx.Response(200, json={}))
        listed = {"results": [], "next": None}
        router.get(f"{API}/issues/", params={"project": "12"}).mock(return_value=httpx.Response(200, json=listed))
        yield router


@when(parsers.parse("Uptime Kuma reports {monitor} {state:w}"))
def kuma_reports(bugsink: MockRouter, monitor: str, state: str) -> None:
    assert deliver(beat(0 if state == "down" else 1, monitor), TOKEN).status_code == 204


@when(parsers.parse("Uptime Kuma's monitor {monitor} of {url} goes {state:w}"))
def kuma_monitor_goes(bugsink: MockRouter, monitor: str, url: str, state: str) -> None:
    assert deliver(beat(0 if state == "down" else 1, monitor, url), TOKEN).status_code == 204


@then(parsers.parse("Bugsink gets the issue of {monitor}"))
def bugsink_gets(bugsink: MockRouter, monitor: str) -> None:
    assert monitor_name(monitor) in bugsink.calls.last.request.read().decode()


@then("Bugsink hears nothing")
def bugsink_hears_nothing(bugsink: MockRouter) -> None:
    assert not bugsink.calls
