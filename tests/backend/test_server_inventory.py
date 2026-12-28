from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete, update
from sqlalchemy.orm import Session

from retrospeedlab.backend.alerts.ci import CiRun
from retrospeedlab.backend.config import SSO, STOPPED_ON_PURPOSE
from retrospeedlab.backend.database import engine, utc_now
from retrospeedlab.backend.hosts.external import RDAP_URL, REGISTRARS, REGISTRY_CACHE
from retrospeedlab.backend.hosts.inventory import HostApps
from retrospeedlab.backend.hosts.model import HostReport
from retrospeedlab.backend.hosts.system import HostSystem
from retrospeedlab.backend.hosts.uptime import HostUptime
from retrospeedlab.backend.live.overlay import Heartbeat
from retrospeedlab.backend.live.router import overlay
from retrospeedlab.backend.main import app
from retrospeedlab.backend.sso.gate import SESSION_COOKIE, SESSION_SALT, Gate

scenarios("features/server_inventory.feature", "features/external_services.feature", "features/kuma_uptime.feature")

UPLOAD = {"X-API-Key": "upload-key"}
KEYS: dict[str, dict[str, str]] = {"no key": {}, "a wrong key": {"X-API-Key": "wrong"}, "the upload key": UPLOAD}
DOMAINS = ["api.retrospeedlab.com", "sso.retrospeedlab.com"]
RUN_AT = "2026-12-14T01:25:01Z"
NGINX = {"name": "nginx", "state": "active", "enabled": True}
# an agent that predates UnitFileState sends no enabled
ENABLED = {"and disabled": False, "and enabled": True, "from an older agent": None}
CERTIFICATES = {"name": "wildcard-certs", "last_run": RUN_AT, "result": "exit-code"}
BACKUPS = {
    "failed": {"name": "backup.sh", "schedule": "30 20 * * *", "last_run": RUN_AT, "failed": True},
    "succeeded": {"name": "backup.sh", "schedule": "30 20 * * *", "last_run": RUN_AT, "failed": False},
    "unlogged": {"name": "backup.sh", "schedule": "30 20 * * *", "last_run": None, "failed": None},
}
AIR = {"on air": True, "off air": False}
PERCENTS = "with {day:f} % over a day and {month:f} % over a month"


def monitor(name: str, domain: str | None, status: str, day: float, month: float) -> dict[str, Any]:
    return {"name": name, "domain": domain, "status": status, "day_percent": day, "month_percent": month}


def metrics(cpu: float, memory: float, disk: str, used: float) -> dict[str, Any]:
    usage = {"memory_percent": memory, "memory_used_bytes": 4, "memory_total_bytes": 10, "cpus": 8, "cpu_percent": cpu}
    loads = {"load_1": 1.5, "load_5": 1.0, "load_15": 0.5}
    disks = {disk: {"percent": used, "used_bytes": 615, "total_bytes": 1000}}
    return {"measured_at": RUN_AT, "disks": disks, **usage, **loads, "gpus": []}


def app_report(name: str, state: str, processes: int) -> dict[str, Any]:
    running = state == "running"
    return {
        "name": name,
        "running": running,
        "processes": processes,
        "cpu_percent": 1.5 if running else 0.0,
        "memory_bytes": 52428800 if running else 0,
        "domains": DOMAINS,
    }


def owner_cookie(discord_id: str) -> str:
    assert SSO is not None
    return Gate(SSO).sign(discord_id, SESSION_SALT)


def system_report(services: list[dict[str, Any]], jobs: list[dict[str, Any]]) -> dict[str, Any]:
    return {"services": services, "units": [NGINX], "timers": [CERTIFICATES], "jobs": jobs}


def registry_answer(expires_in: timedelta) -> httpx.Response:
    expiry = (utc_now() + expires_in).isoformat()
    return httpx.Response(200, json={"events": [{"eventAction": "expiration", "eventDate": expiry}]})


def heartbeat(on_air: bool) -> Heartbeat:
    video = {"ready_state": 4, "paused": False, "dropped_frames": 0, "total_frames": 900}
    return Heartbeat.model_validate(
        {
            "page": "page-1",
            "build": None,
            "on_air": on_air,
            "scene": "run",
            "uptime_seconds": 600.0,
            "frame_age_seconds": 1.5,
            "data_age_seconds": 0.8,
            "reloads": 0,
            "reloaded_at": None,
            "reload_reason": None,
            "heap_mb": None,
            "video": {**video, "stalled": 0, "waiting": 0, "errors": 0},
        }
    )


@pytest.fixture(autouse=True)
def no_reports() -> None:
    with Session(engine) as session:
        for table in (HostApps, HostSystem, HostUptime, HostReport, CiRun):
            session.execute(delete(table))
        session.commit()
    overlay.pages = {}


@pytest.fixture(autouse=True)
def registry() -> Iterator[respx.MockRouter]:
    REGISTRY_CACHE.clear()
    with respx.mock(assert_all_called=False) as router:
        for domain in REGISTRARS.values():
            router.get(RDAP_URL.format(domain=domain), name=domain).mock(return_value=registry_answer(timedelta(400)))
        yield router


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


@given(parsers.parse("the owner stopped the app {name} on purpose"))
def stopped_on_purpose(name: str) -> None:
    assert name in STOPPED_ON_PURPOSE


@given(
    parsers.parse("mado reports its metrics with {cpu:g} % CPU, {memory:g} % memory and the disk {disk} at {used:g} %")
)
def mado_reports_metrics(cpu: float, memory: float, disk: str, used: float) -> None:
    report = metrics(cpu, memory, disk, used)
    assert TestClient(app).put("/hosts/mado", json=report, headers=UPLOAD).status_code == 204


@given(parsers.parse("the report of mado is {minutes:d} minutes old"))
def report_aged(minutes: int) -> None:
    with Session(engine) as session:
        aged = utc_now() - timedelta(minutes=minutes)
        session.execute(update(HostApps).where(HostApps.host == "mado").values(received_at=aged))
        session.commit()


@given(parsers.parse("mado reports the database {name} running and linked to {linked}"))
def mado_reports_database(name: str, linked: str) -> None:
    database = {"name": name, "plugin": "postgres", "running": True, "data_bytes": 1048576, "links": [linked]}
    report = system_report([database], [BACKUPS["failed"]])
    assert TestClient(app).put("/hosts/mado/system", json=report, headers=UPLOAD).status_code == 204


@given(parsers.parse("mado reports the service redis-server inactive {unit_file_state}"))
def mado_reports_service(unit_file_state: str) -> None:
    enabled = ENABLED[unit_file_state]
    unit = {"name": "redis-server", "state": "inactive"} | ({} if enabled is None else {"enabled": enabled})
    report = {"services": [], "units": [unit], "timers": [], "jobs": []}
    assert TestClient(app).put("/hosts/mado/system", json=report, headers=UPLOAD).status_code == 204


@given(parsers.parse("kamado reports the job backup.sh {outcome}"))
def kamado_reports_backup(outcome: str) -> None:
    report = system_report([], [BACKUPS[outcome]])
    assert TestClient(app).put("/hosts/kamado/system", json=report, headers=UPLOAD).status_code == 204


@given(parsers.parse("the system report of mado is {minutes:d} minutes old"))
def system_report_aged(minutes: int) -> None:
    with Session(engine) as session:
        aged = utc_now() - timedelta(minutes=minutes)
        session.execute(update(HostSystem).where(HostSystem.host == "mado").values(received_at=aged))
        session.commit()


@given(parsers.parse("the last CI run on main ended with {conclusion}"))
def ci_run(conclusion: str) -> None:
    with Session(engine) as session:
        url = "https://github.com/datenwissenschaften/retro-speedlab-suite/actions/runs/1"
        run = CiRun(repository="retro-speedlab-suite", workflow="CI", conclusion=conclusion, failed_jobs=[], url=url)
        session.add(run)
        session.commit()


@given(parsers.parse("the registry says {domain} expires in {days:d} days"))
def registry_says(registry: respx.MockRouter, domain: str, days: int) -> None:
    registry.routes[domain].mock(return_value=registry_answer(timedelta(days=days)))


@given("the registry does not answer")
def registry_silent(registry: respx.MockRouter) -> None:
    for domain in REGISTRARS.values():
        registry.routes[domain].mock(side_effect=httpx.ConnectError("the registry is down"))


@given(parsers.parse("the stream overlay reported {air} a minute ago"))
def overlay_reported(air: str) -> None:
    overlay.receive(heartbeat(AIR[air]), utc_now() - timedelta(minutes=1))


@pytest.fixture
def monitors() -> list[dict[str, Any]]:
    return []


def report_monitors(monitors: list[dict[str, Any]]) -> None:
    assert TestClient(app).put("/hosts/kura/uptime", json={"monitors": monitors}, headers=UPLOAD).status_code == 204


@given(parsers.parse(f"kura reports the monitor of {{domain}} {{status:w}} {PERCENTS}"))
def kura_reports_monitor(monitors: list[dict[str, Any]], domain: str, status: str, day: float, month: float) -> None:
    monitors.append(monitor(domain, domain, status, day, month))
    report_monitors(monitors)


@given(parsers.parse(f"kura reports the push monitor {{name}} {{status:w}} {PERCENTS}"))
def kura_reports_push(monitors: list[dict[str, Any]], name: str, status: str, day: float, month: float) -> None:
    monitors.append(monitor(name, None, status, day, month))
    report_monitors(monitors)


@given(parsers.parse("the uptime report is {minutes:d} minutes old"))
def uptime_aged(minutes: int) -> None:
    with Session(engine) as session:
        session.execute(update(HostUptime).values(received_at=utc_now() - timedelta(minutes=minutes)))
        session.commit()


@given(parsers.parse("a visitor {signed_in}"))
def visitor_signs_in(visitor: TestClient, signed_in: str) -> None:
    assert SSO is not None
    accounts = {"with a session of another account": "2002", "with the owner's session": SSO.owner_id}
    if signed_in in accounts:
        visitor.cookies.set(SESSION_COOKIE, owner_cookie(accounts[signed_in]))


def owner_inventory() -> dict[str, Any]:
    assert SSO is not None
    owner = TestClient(app, cookies={SESSION_COOKIE: owner_cookie(SSO.owner_id)})
    read = owner.get("/admin/inventory")
    assert read.status_code == 200
    return read.json()


@when("the owner reads the inventory", target_fixture="inventory")
def owner_reads() -> dict[str, dict[str, Any]]:
    return {server["host"]: server for server in owner_inventory()["servers"]}


@when("the owner reads the outside services", target_fixture="external")
def owner_reads_external() -> list[dict[str, Any]]:
    return owner_inventory()["external"]


@when("the visitor reads the inventory")
def visitor_reads(visitor: TestClient, answer: dict[str, httpx.Response]) -> None:
    answer["response"] = visitor.get("/admin/inventory")


@when(parsers.parse("{server} reports its apps with {key}"))
def server_reports(server: str, key: str, answer: dict[str, httpx.Response]) -> None:
    report = {"apps": [app_report("retro-speedlab-lake", "running", 1)]}
    answer["response"] = TestClient(app).put(f"/hosts/{server}/apps", json=report, headers=KEYS[key])


@when(parsers.parse("{server} reports its system with {key}"))
def server_reports_system(server: str, key: str, answer: dict[str, httpx.Response]) -> None:
    report = system_report([], [BACKUPS["unlogged"]])
    answer["response"] = TestClient(app).put(f"/hosts/{server}/system", json=report, headers=KEYS[key])


@when(parsers.parse("{server} reports its uptime with {key}"))
def server_reports_uptime(server: str, key: str, answer: dict[str, httpx.Response]) -> None:
    report = {"monitors": [monitor("Backup nightly", None, "up", 100.0, 100.0)]}
    answer["response"] = TestClient(app).put(f"/hosts/{server}/uptime", json=report, headers=KEYS[key])


@then(parsers.parse("the answer is {status:d}"))
def answered(answer: dict[str, httpx.Response], status: int) -> None:
    assert answer["response"].status_code == status


@then(parsers.parse("mado is online with the app {name} {state} with {processes:d} processes"))
def mado_online(inventory: dict[str, dict[str, Any]], name: str, state: str, processes: int) -> None:
    mado = inventory["mado"]
    assert (mado["role"], mado["online"], mado["reported_at"] is not None) == ("web server", True, True)
    assert mado["apps"] == [app_report(name, state, processes) | {"stopped_on_purpose": False}]


@then(parsers.parse("the app {name} on mado is {kind}"))
def mado_app_kind(inventory: dict[str, dict[str, Any]], name: str, kind: str) -> None:
    kinds = {"stopped on purpose": True, "not stopped on purpose": False}
    assert [(app["name"], app["stopped_on_purpose"]) for app in inventory["mado"]["apps"]] == [(name, kinds[kind])]


@then("kura and kamado are off without a report")
def others_off(inventory: dict[str, dict[str, Any]]) -> None:
    for host in ("kura", "kamado"):
        assert (inventory[host]["online"], inventory[host]["reported_at"], inventory[host]["apps"]) == (False, None, [])


@then(parsers.parse("mado shows {cpu:g} % CPU, {memory:g} % memory and the disk {disk} at {used:g} %"))
def mado_metrics(inventory: dict[str, dict[str, Any]], cpu: float, memory: float, disk: str, used: float) -> None:
    assert inventory["mado"]["metrics"] == metrics(cpu, memory, disk, used)


@then("kura and kamado show no metrics")
def others_unmeasured(inventory: dict[str, dict[str, Any]]) -> None:
    assert (inventory["kura"]["metrics"], inventory["kamado"]["metrics"]) == (None, None)


@then(parsers.parse("mado is off since its last report with the app {name} still listed"))
def mado_off(inventory: dict[str, dict[str, Any]], name: str) -> None:
    mado = inventory["mado"]
    assert (mado["online"], mado["reported_at"] is not None) == (False, True)
    assert [listed["name"] for listed in mado["apps"]] == [name]


@then(parsers.parse("mado shows the database {name} running and linked to {linked}"))
def mado_database(inventory: dict[str, dict[str, Any]], name: str, linked: str) -> None:
    database = {"name": name, "plugin": "postgres", "running": True, "data_bytes": 1048576, "links": [linked]}
    assert inventory["mado"]["system"]["services"] == [database]


@then("mado shows the service nginx active, the timer wildcard-certs failed and the job backup.sh failed")
def mado_system(inventory: dict[str, dict[str, Any]]) -> None:
    system = inventory["mado"]["system"]
    assert (system["units"], system["timers"], system["jobs"]) == ([NGINX], [CERTIFICATES], [BACKUPS["failed"]])


@then(parsers.parse("mado shows the service redis-server inactive {unit_file_state}"))
def mado_service(inventory: dict[str, dict[str, Any]], unit_file_state: str) -> None:
    unit = {"name": "redis-server", "state": "inactive", "enabled": ENABLED[unit_file_state]}
    assert inventory["mado"]["system"]["units"] == [unit]


@then(parsers.parse("the system report of mado is {freshness}"))
def system_freshness(inventory: dict[str, dict[str, Any]], freshness: str) -> None:
    assert inventory["mado"]["system"]["stale"] is (freshness == "stale")


@then("mado has no system report")
def no_system(inventory: dict[str, dict[str, Any]]) -> None:
    assert inventory["mado"]["system"] is None


def named(names: str) -> list[str]:
    return names.replace(" and ", ", ").split(", ")


@then(parsers.parse("the outside services are {names}"))
def outside_services(external: list[dict[str, Any]], names: str) -> None:
    assert [service["name"] for service in external] == named(names)
    assert all(service["role"] and service["detail"] for service in external)


@then(parsers.parse("{names} are unknown"))
def unknown_services(external: list[dict[str, Any]], names: str) -> None:
    statuses = {service["name"]: service["status"] for service in external}
    assert {name: statuses[name] for name in named(names)} == dict.fromkeys(named(names), "unknown")


@then(parsers.parse("the outside service {name} is {status}"))
def service_status(external: list[dict[str, Any]], name: str, status: str) -> None:
    assert {service["name"]: service["status"] for service in external}[name] == status


@then(parsers.parse(f"mado shows the monitor of {{domain}} {{status:w}} {PERCENTS}"))
def mado_monitor(inventory: dict[str, dict[str, Any]], domain: str, status: str, day: float, month: float) -> None:
    assert inventory["mado"]["monitors"] == [monitor(domain, domain, status, day, month)]


@then(parsers.parse(f"mado sums up {{count:d}} {{noun:w}} and {{down:d}} down {PERCENTS}"))
def mado_summary(
    inventory: dict[str, dict[str, Any]], count: int, noun: str, down: int, day: float, month: float
) -> None:
    expected = {"monitors": count, "down": down, "day_percent": day, "month_percent": month}
    assert inventory["mado"]["uptime"] == expected


@then("kura and kamado show no monitors")
def others_unwatched(inventory: dict[str, dict[str, Any]]) -> None:
    for host in ("kura", "kamado"):
        assert (inventory[host]["monitors"], inventory[host]["uptime"]) == ([], None)


@then("mado shows no monitors")
def mado_unwatched(inventory: dict[str, dict[str, Any]]) -> None:
    assert (inventory["mado"]["monitors"], inventory["mado"]["uptime"]) == ([], None)


@then("the uptime is fresh without other checks")
def uptime_fresh() -> None:
    uptime = owner_inventory()["uptime"]
    assert (uptime["stale"], uptime["others"]) == (False, [])


@then(parsers.parse("the other checks are {names}"))
def other_checks(names: str) -> None:
    assert [check["name"] for check in owner_inventory()["uptime"]["others"]] == named(names)


@then("the uptime is stale")
def uptime_stale() -> None:
    assert owner_inventory()["uptime"]["stale"] is True


@then("the inventory has no uptime")
def no_uptime() -> None:
    assert owner_inventory()["uptime"] is None
