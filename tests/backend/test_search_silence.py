import asyncio
import gzip
import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.alerts import gather
from retrospeedlab.backend.alerts.rules import ALERTS
from retrospeedlab.backend.alerts.watch import AlertWatch
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.games.runs import GameRun
from retrospeedlab.backend.hosts.inventory import HostApps
from retrospeedlab.backend.live.router import overlay
from retrospeedlab.backend.live.store import SNAPSHOT, LiveStore
from retrospeedlab.backend.stall.watchdog import StallWatch

from .moments import IDLE, speedrun_metadata
from .test_alerts import BUGSINK, fake_bugsink

scenarios("features/search_silence.feature")

NOW = datetime(2026, 12, 14, 23, 36, tzinfo=UTC)
DISCORD = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
RUNNER_ALERT = "runner_silent:runner"


@pytest.fixture(autouse=True)
def no_reports(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gather, "rows", lambda table: [])
    monkeypatch.setattr(gather, "fetch_monitors", lambda page: [])
    with Session(engine) as session:
        for table in (HostApps, GameRun):
            session.execute(delete(table))
        session.commit()


# Bugsink and Discord are the only services mocked, so any other request fails the scenario
@pytest.fixture
def services() -> Iterator[tuple[dict[str, dict], respx.Route]]:
    with respx.mock:
        issues = fake_bugsink()
        yield issues, respx.post(url__startswith=DISCORD_API).mock(return_value=httpx.Response(200))


@pytest.fixture
def store(tmp_path: Path) -> LiveStore:
    return LiveStore(tmp_path)


def publish(store: LiveStore, at: datetime) -> None:
    metadata = speedrun_metadata(7, 74.76, None, IDLE)
    metadata["speedrun"]["updated_at"] = at.isoformat()
    metadata["speedrun"]["events"] = [{"at": at.isoformat(), "kind": "found", "state": "Level8", "frames": 900}]
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": metadata}).encode()))


def check(store: LiveStore, minute: int) -> None:
    now = NOW + timedelta(minutes=minute)
    started = NOW - timedelta(minutes=1)
    asyncio.run(AlertWatch(ALERTS.rules, gather.Gatherer(ALERTS, store, overlay, None, started), BUGSINK).check(now))
    asyncio.run(StallWatch(store, DISCORD, None, started).check(now))


@given(parsers.parse("the GPU server last listed the runner with {processes:d} processes"))
def runner_listed(processes: int) -> None:
    runner = {
        "name": gather.RUNNER_APP,
        "running": processes > 0,
        "processes": processes,
        "cpu_percent": 0,
        "memory_bytes": 0,
        "domains": [],
    }
    with Session(engine) as session:
        session.add(HostApps(host=gather.RUNNER_HOST, received_at=NOW - timedelta(hours=5), apps=[runner]))
        session.commit()


@given(parsers.parse("the search last reported {minutes:d} minutes ago"))
def last_reported(store: LiveStore, minutes: int) -> None:
    publish(store, NOW - timedelta(minutes=minutes))


@when(parsers.parse("the watches check {times:d} times"))
def watches_check(services: tuple[dict[str, dict], respx.Route], store: LiveStore, times: int) -> None:
    for minute in range(times):
        check(store, minute)


@when("the search reports again and the watches check")
def reports_again(services: tuple[dict[str, dict], respx.Route], store: LiveStore) -> None:
    publish(store, NOW + timedelta(minutes=10))
    check(store, 10)


@then("Bugsink holds no runner alert")
def no_runner_alert(services: tuple[dict[str, dict], respx.Route]) -> None:
    assert RUNNER_ALERT not in services[0]


@then("Bugsink holds one runner alert, resolved")
def one_resolved_alert(services: tuple[dict[str, dict], respx.Route]) -> None:
    assert services[0][RUNNER_ALERT]["is_resolved"]


@then("nothing is posted on Discord")
def nothing_on_discord(services: tuple[dict[str, dict], respx.Route]) -> None:
    assert not services[1].called
