from datetime import timedelta
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete, update
from sqlalchemy.orm import Session

from retrospeedlab.backend.config import SSO
from retrospeedlab.backend.database import engine, utc_now
from retrospeedlab.backend.hosts.inventory import HostApps
from retrospeedlab.backend.main import app
from retrospeedlab.backend.sso.gate import SESSION_COOKIE, SESSION_SALT, Gate

scenarios("features/server_inventory.feature")

UPLOAD = {"X-API-Key": "upload-key"}
KEYS: dict[str, dict[str, str]] = {"no key": {}, "a wrong key": {"X-API-Key": "wrong"}, "the upload key": UPLOAD}
DOMAIN = "api.retrospeedlab.com"


def app_report(name: str, state: str, processes: int) -> dict[str, Any]:
    running = state == "running"
    return {
        "name": name,
        "running": running,
        "processes": processes,
        "cpu_percent": 1.5 if running else 0.0,
        "memory_bytes": 52428800 if running else 0,
        "domains": [DOMAIN],
    }


def owner_cookie(discord_id: str) -> str:
    assert SSO is not None
    return Gate(SSO).sign(discord_id, SESSION_SALT)


@pytest.fixture(autouse=True)
def no_reports() -> None:
    with Session(engine) as session:
        session.execute(delete(HostApps))
        session.commit()


@pytest.fixture
def visitor() -> TestClient:
    return TestClient(app)


@pytest.fixture
def answer() -> dict[str, httpx.Response]:
    return {}


@given(parsers.parse("mado reports the app {name} {state} with {processes:d} processes"))
def mado_reports(name: str, state: str, processes: int) -> None:
    report = {"apps": [app_report(name, state, processes)]}
    assert TestClient(app).put("/hosts/mado/apps", json=report, headers=UPLOAD).status_code == 204


@given(parsers.parse("the report of mado is {minutes:d} minutes old"))
def report_aged(minutes: int) -> None:
    with Session(engine) as session:
        aged = utc_now() - timedelta(minutes=minutes)
        session.execute(update(HostApps).where(HostApps.host == "mado").values(received_at=aged))
        session.commit()


@given(parsers.parse("a visitor {signed_in}"))
def visitor_signs_in(visitor: TestClient, signed_in: str) -> None:
    assert SSO is not None
    accounts = {"with a session of another account": "2002", "with the owner's session": SSO.owner_id}
    if signed_in in accounts:
        visitor.cookies.set(SESSION_COOKIE, owner_cookie(accounts[signed_in]))


@when("the owner reads the inventory", target_fixture="inventory")
def owner_reads() -> dict[str, dict[str, Any]]:
    assert SSO is not None
    owner = TestClient(app, cookies={SESSION_COOKIE: owner_cookie(SSO.owner_id)})
    read = owner.get("/admin/inventory")
    assert read.status_code == 200
    return {server["host"]: server for server in read.json()}


@when("the visitor reads the inventory")
def visitor_reads(visitor: TestClient, answer: dict[str, httpx.Response]) -> None:
    answer["response"] = visitor.get("/admin/inventory")


@when(parsers.parse("{server} reports its apps with {key}"))
def server_reports(server: str, key: str, answer: dict[str, httpx.Response]) -> None:
    report = {"apps": [app_report("retro-speedlab-lake", "running", 1)]}
    answer["response"] = TestClient(app).put(f"/hosts/{server}/apps", json=report, headers=KEYS[key])


@then(parsers.parse("the answer is {status:d}"))
def answered(answer: dict[str, httpx.Response], status: int) -> None:
    assert answer["response"].status_code == status


@then(parsers.parse("mado is online with the app {name} {state} with {processes:d} processes"))
def mado_online(inventory: dict[str, dict[str, Any]], name: str, state: str, processes: int) -> None:
    mado = inventory["mado"]
    assert (mado["role"], mado["online"], mado["reported_at"] is not None) == ("web server", True, True)
    assert mado["apps"] == [app_report(name, state, processes)]


@then("kura and kamado are off without a report")
def others_off(inventory: dict[str, dict[str, Any]]) -> None:
    for host in ("kura", "kamado"):
        assert (inventory[host]["online"], inventory[host]["reported_at"], inventory[host]["apps"]) == (False, None, [])


@then(parsers.parse("mado is off since its last report with the app {name} still listed"))
def mado_off(inventory: dict[str, dict[str, Any]], name: str) -> None:
    mado = inventory["mado"]
    assert (mado["online"], mado["reported_at"] is not None) == (False, True)
    assert [listed["name"] for listed in mado["apps"]] == [name]
