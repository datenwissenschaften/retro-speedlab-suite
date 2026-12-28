from contextlib import nullcontext
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from uptime_kuma_api import UptimeKumaApi

from deploy.hosts.uptime.kuma import MONITORS_FILE, Kuma, add, load, missing, report, retired, stale

scenarios("features/kuma_uptime.feature")

BEATS = {"up": 1, "down": 0, "pending": 2, "maintenance": 3}
INTERVAL_SECONDS = 60
SHORTEST_SECONDS = 60
LONGEST_SECONDS = 600
HTTPS = "https://"
PERCENTS = "with {day:g} % over a day and {month:g} % over a month"


@pytest.fixture
def kuma() -> dict[str, Any]:
    return {"monitors": [], "heartbeats": {}, "uptime": {}}


def key_of(kuma: dict[str, Any], name: str) -> int:
    return next(monitor["id"] for monitor in kuma["monitors"] if monitor["name"] == name)


@given(parsers.parse("Kuma watches {url} as the {state:w} monitor {name} whose last beat is {beat:w}"))
def kuma_watches(kuma: dict[str, Any], url: str, state: str, name: str, beat: str) -> None:
    key = len(kuma["monitors"]) + 1
    kuma["monitors"].append({"id": key, "name": name, "url": url, "active": state == "active"})
    kuma["heartbeats"][key] = [] if beat == "missing" else [{"status": BEATS[beat]}]


@given(parsers.parse("Kuma sent the heartbeat list of {name} again ending with {beat:w}"))
def kuma_sent_again(kuma: dict[str, Any], name: str, beat: str) -> None:
    kuma["heartbeats"][key_of(kuma, name)].append([{"status": BEATS["up"]}, {"status": BEATS[beat]}])


@given(parsers.parse("Kuma measured {day:g} of a day and {month:g} of a month for {name}"))
def kuma_measured(kuma: dict[str, Any], day: float, month: float, name: str) -> None:
    kuma["uptime"][key_of(kuma, name)] = {24: day, 720: month}


@when("the reader turns what Kuma shows into the report", target_fixture="reported")
def reader_reports(kuma: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {monitor["name"]: monitor for monitor in report(kuma["monitors"], kuma["heartbeats"], kuma["uptime"])}


@when(parsers.parse("the list asks for {first} and {second}"), target_fixture="added")
def list_asks(kuma: dict[str, Any], first: str, second: str) -> dict[str, int]:
    return missing({first: INTERVAL_SECONDS, second: INTERVAL_SECONDS}, kuma["monitors"])


@when(parsers.parse("the list retires {url}"), target_fixture="removed")
def list_retires(kuma: dict[str, Any], url: str) -> list[int]:
    return stale([url], kuma["monitors"])


@when("the reader loads the monitor list", target_fixture="listed")
def reader_loads() -> dict[str, int]:
    return load(MONITORS_FILE)


@then(parsers.parse(f"{{name}} is reported for {{domain}} {{status:w}} {PERCENTS}"))
def reported_fully(
    reported: dict[str, dict[str, Any]], name: str, domain: str, status: str, day: float, month: float
) -> None:
    found = reported[name]
    assert (found["name"], found["domain"], found["status"]) == (name, domain, status)
    assert (found["day_percent"], found["month_percent"]) == (pytest.approx(day), pytest.approx(month))


@then(parsers.parse("{name} is reported as {status:w}"))
def reported_status(reported: dict[str, dict[str, Any]], name: str, status: str) -> None:
    assert reported[name]["status"] == status


@then(parsers.parse("{name} is reported without a domain"))
def reported_without_domain(reported: dict[str, dict[str, Any]], name: str) -> None:
    assert reported[name]["domain"] is None


@then(parsers.parse("only {url} is added"))
def only_added(added: dict[str, int], url: str) -> None:
    assert added == {url: INTERVAL_SECONDS}


@then("every listed URL is HTTPS, listed once, and checked every one to ten minutes")
def list_sound(listed: dict[str, int]) -> None:
    lines = [line.split(": ")[0].strip() for line in MONITORS_FILE.read_text(encoding="utf-8").splitlines()]
    written = [line for line in lines if line.startswith(HTTPS)]
    assert sorted(written) == sorted(listed)
    assert all(SHORTEST_SECONDS <= interval <= LONGEST_SECONDS for interval in listed.values())


@then(parsers.parse("only the monitor {name} is removed"))
def only_removed(kuma: dict[str, Any], removed: list[int], name: str) -> None:
    assert removed == [key_of(kuma, name)]


@then("no retired URL is listed")
def retired_not_listed(listed: dict[str, int]) -> None:
    assert retired(MONITORS_FILE)
    assert not set(retired(MONITORS_FILE)) & listed.keys()


@then(parsers.parse("{url} is retired"))
def url_retired(url: str) -> None:
    assert url in retired(MONITORS_FILE)


@when(parsers.parse("the reader adds {url} to Kuma"), target_fixture="sent")
def reader_adds(monkeypatch: pytest.MonkeyPatch, url: str) -> list[dict[str, Any]]:
    sent: list[dict[str, Any]] = []

    def call(_api: UptimeKumaApi, _event: str, data: dict[str, Any]) -> None:
        sent.append(data)

    def wait(_api: Kuma, _event: str) -> nullcontext[None]:
        return nullcontext()

    monkeypatch.setattr(Kuma, "version", "2.5.13")
    monkeypatch.setattr(Kuma, "wait_for_event", wait)
    monkeypatch.setattr(UptimeKumaApi, "_call", call)
    add(Kuma.__new__(Kuma), {url: INTERVAL_SECONDS}, [1])
    return sent


@then(parsers.parse("Kuma receives {url} with an empty list of conditions"))
def kuma_receives(sent: list[dict[str, Any]], url: str) -> None:
    assert [(monitor["url"], monitor["conditions"]) for monitor in sent] == [(url, [])]
