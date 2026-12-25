import asyncio
import json
import tomllib
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.alerts.rules import ALERTS
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.hosts.stopped import CORE_UNITS, StoppedUnit, StoppedUnitWatch
from retrospeedlab.backend.hosts.system import HostSystem

scenarios("features/stopped_units.feature")

NOW = datetime(2026, 12, 25, 6, 34, tzinfo=UTC)
OWNER = "1001"
DIRECT = "dm-1"
VERBS = Path("deploy/ops/verbs.toml")


@pytest.fixture(autouse=True)
def no_reports() -> None:
    with Session(engine) as session:
        for table in (HostSystem, StoppedUnit):
            session.execute(delete(table))
        session.commit()


@pytest.fixture
def discord() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_called=False) as router:
        router.post(f"{DISCORD_API}/users/@me/channels").mock(return_value=httpx.Response(200, json={"id": DIRECT}))
        router.post(f"{DISCORD_API}/channels/{DIRECT}/messages", name="message").mock(
            return_value=httpx.Response(200, json={"id": "m-1"})
        )
        yield router


@pytest.fixture
def watch() -> StoppedUnitWatch:
    return StoppedUnitWatch(ALERTS.rules.unit_stopped, "bot-token", OWNER)


def reports(host: str, unit: str, state: str) -> None:
    units = [{"name": unit, "state": state, "enabled": True}]
    report = {"services": [], "units": units, "timers": [], "jobs": []}
    with Session(engine) as session:
        session.merge(HostSystem(host=host, received_at=NOW, report=report))
        session.commit()


def checks(watch: StoppedUnitWatch, minutes: int) -> None:
    asyncio.run(watch.check(NOW))
    asyncio.run(watch.check(NOW + timedelta(minutes=minutes)))


def messages(discord: respx.MockRouter) -> list[str]:
    return [json.loads(call.request.content)["content"] for call in discord.routes["message"].calls]


@given(parsers.parse("{host} reports {unit} {state}"))
def host_reports(host: str, unit: str, state: str) -> None:
    reports(host, unit, state)


@given(parsers.parse("the stopped unit watch has checked now and {minutes:d} minutes later"))
@when(parsers.parse("the stopped unit watch checks now and {minutes:d} minutes later"))
def watch_checks(watch: StoppedUnitWatch, discord: respx.MockRouter, errors: list[str], minutes: int) -> None:
    checks(watch, minutes)


@when("kura reports nginx active and the watch checks")
def back(watch: StoppedUnitWatch, discord: respx.MockRouter) -> None:
    reports("kura", "nginx", "active")
    asyncio.run(watch.check(NOW + timedelta(minutes=4)))


@when(parsers.parse("the backend restarts and the watch checks now and {minutes:d} minutes later"))
def restart_checks(watch: StoppedUnitWatch, discord: respx.MockRouter, minutes: int) -> None:
    checks(StoppedUnitWatch(watch.rule, watch.token, watch.owner), minutes)


@then(parsers.parse("the owner gets one message: {text}"))
def one_message(discord: respx.MockRouter, text: str) -> None:
    assert messages(discord) == [f"🔴 **{ALERTS.rules.unit_stopped.title}:** {text}"]


@then("Bugsink gets the same message")
def bugsink_gets(discord: respx.MockRouter, errors: list[str]) -> None:
    # the backend's loguru integration sends every logged error to Bugsink
    assert errors == messages(discord)


@then(parsers.parse("the owner's latest message says {text}"))
def latest_message(discord: respx.MockRouter, text: str) -> None:
    assert messages(discord)[-1] == f"🟢 {text}"


@then("the owner gets no message")
def no_message(discord: respx.MockRouter) -> None:
    assert messages(discord) == []


@then("the watched units are the core units of the ops verb table")
def core_units() -> None:
    assert CORE_UNITS == tuple(tomllib.loads(VERBS.read_text())["arguments"]["core_unit"]["values"])
