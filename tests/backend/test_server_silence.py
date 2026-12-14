import asyncio
import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.alerts.rules import ALERTS
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.hosts.inventory import HostApps
from retrospeedlab.backend.hosts.model import HostMetrics, HostReport, host_report
from retrospeedlab.backend.hosts.silence import SilenceWatch, SilentHost
from retrospeedlab.backend.hosts.system import HostSystem
from retrospeedlab.backend.main import app

scenarios("features/server_silence.feature")

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
UPLOAD = {"X-API-Key": "upload-key"}
OWNER = "1001"
DIRECT = "dm-1"
SYSTEM = {"services": [], "units": [], "timers": [], "jobs": []}
METRICS = {
    "measured_at": NOW.isoformat(),
    "disks": {"root": {"percent": 61.5, "used_bytes": 615, "total_bytes": 1000}},
    "memory_percent": 40.0,
    "memory_used_bytes": 4,
    "memory_total_bytes": 10,
    "load_1": 1.5,
    "load_5": 1.0,
    "load_15": 0.5,
    "cpus": 8,
    "cpu_percent": 12.5,
    "gpus": [],
}


@pytest.fixture(autouse=True)
def no_reports() -> None:
    with Session(engine) as session:
        for table in (HostApps, HostSystem, HostReport, SilentHost):
            session.execute(delete(table))
        session.commit()


# only Discord is mocked, so a request to Bugsink or Uptime Kuma fails the scenario
@pytest.fixture
def discord() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_called=False) as router:
        router.post(f"{DISCORD_API}/users/@me/channels", name="direct").mock(
            return_value=httpx.Response(200, json={"id": DIRECT})
        )
        router.post(f"{DISCORD_API}/channels/{DIRECT}/messages", name="message").mock(
            return_value=httpx.Response(200, json={"id": "m-1"})
        )
        yield router


@pytest.fixture
def watch() -> SilenceWatch:
    return SilenceWatch(ALERTS.rules.host_silent, "bot-token", OWNER, NOW - timedelta(minutes=1))


def stored(row: HostApps | HostSystem | HostReport) -> None:
    with Session(engine) as session:
        session.merge(row)
        session.commit()


def apps(host: str) -> HostApps:
    return HostApps(host=host, received_at=NOW, apps=[])


def messages(discord: respx.MockRouter) -> list[str]:
    return [json.loads(call.request.content)["content"] for call in discord.routes["message"].calls]


@given(parsers.parse("{first} and {second} report their apps now"))
def report_apps(first: str, second: str) -> None:
    for host in (first, second):
        stored(apps(host))


@given(parsers.parse("kura last reported its system {minutes:d} minutes ago"))
def kura_system(minutes: int) -> None:
    stored(HostSystem(host="kura", received_at=NOW - timedelta(minutes=minutes), report=SYSTEM))


@given("kura sends only host metrics now")
def kura_metrics() -> None:
    stored(host_report("kura", HostMetrics.model_validate(METRICS)))


@given(parsers.parse("the backend started {minutes:d} minutes ago"))
def backend_started(watch: SilenceWatch, minutes: int) -> None:
    watch.started = NOW - timedelta(minutes=minutes)


@given("the silence watch has checked")
def checked(watch: SilenceWatch, discord: respx.MockRouter) -> None:
    asyncio.run(watch.check(NOW))


@when("the silence watch checks twice")
def checks_twice(watch: SilenceWatch, discord: respx.MockRouter) -> None:
    asyncio.run(watch.check(NOW))
    asyncio.run(watch.check(NOW + timedelta(seconds=30)))


@when("kura reports its apps now and the silence watch checks")
def kura_back(watch: SilenceWatch, discord: respx.MockRouter) -> None:
    stored(apps("kura"))
    asyncio.run(watch.check(NOW))


def restarted(watch: SilenceWatch) -> SilenceWatch:
    return SilenceWatch(watch.rule, watch.token, watch.owner, NOW)


@when("the backend restarts and the silence watch checks")
def restart_checks(watch: SilenceWatch, discord: respx.MockRouter) -> None:
    asyncio.run(restarted(watch).check(NOW + timedelta(minutes=1)))


@when("the backend restarts, kura reports its apps now and the silence watch checks twice")
def restart_back(watch: SilenceWatch, discord: respx.MockRouter) -> None:
    fresh = restarted(watch)
    stored(apps("kura"))
    asyncio.run(fresh.check(NOW))
    asyncio.run(fresh.check(NOW + timedelta(seconds=30)))


@when(parsers.parse("{server} sends host metrics with the upload key"), target_fixture="answered")
def send_metrics(server: str) -> int:
    return TestClient(app).put(f"/hosts/{server}", json=METRICS, headers=UPLOAD).status_code


@then(parsers.parse("the owner gets one message: {text}"))
def one_message(discord: respx.MockRouter, text: str) -> None:
    assert messages(discord) == [f"🔴 **{ALERTS.rules.host_silent.title}:** {text}"]
    assert json.loads(discord.routes["direct"].calls[0].request.content) == {"recipient_id": OWNER}


@then(parsers.parse("the owner's latest message says {text}"))
def latest_message(discord: respx.MockRouter, text: str) -> None:
    assert messages(discord)[-1] == f"🟢 {text}"


@then(parsers.parse("the owner got {count:d} messages"))
def message_count(discord: respx.MockRouter, count: int) -> None:
    assert len(messages(discord)) == count


@then("the owner gets no message")
def no_message(discord: respx.MockRouter) -> None:
    assert messages(discord) == []


@then(parsers.parse("the answer is {status:d}"))
def answer(answered: int, status: int) -> None:
    assert answered == status
