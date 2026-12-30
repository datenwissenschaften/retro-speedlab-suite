from contextlib import nullcontext
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from uptime_kuma_api import MonitorType, UptimeKumaApi

from deploy.hosts.uptime.kuma import LIST_URL, Kuma, Listing, add, listing, measured, missing, rekeyed, report, stale

scenarios("features/kuma_uptime.feature")

MONITORS_FILE = Path(__file__).parents[2] / "deploy/hosts/uptime/monitors.yaml"
REPOSITORY = "https://raw.githubusercontent.com/datenwissenschaften/retro-speedlab-suite/main/"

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
    kuma["monitors"].append(
        {"id": key, "name": name, "url": url, "type": MonitorType.HTTP, "active": state == "active"}
    )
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


def loaded() -> Listing:
    return listing(MONITORS_FILE.read_text(encoding="utf-8"))


@when("the reader loads the monitor list", target_fixture="listed")
def reader_loads() -> dict[str, int]:
    return loaded().monitors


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
    assert sorted(written) == sorted([*listed, *loaded().keywords])
    assert all(SHORTEST_SECONDS <= interval <= LONGEST_SECONDS for interval in listed.values())


@then(parsers.parse("only the monitor {name} is removed"))
def only_removed(kuma: dict[str, Any], removed: list[int], name: str) -> None:
    assert removed == [key_of(kuma, name)]


@then("no retired URL is listed")
def retired_not_listed(listed: dict[str, int]) -> None:
    assert loaded().retired
    assert not set(loaded().retired) & listed.keys()


@then(parsers.parse("{url} is retired"))
def url_retired(url: str) -> None:
    assert url in loaded().retired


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


@given(parsers.parse("Kuma checks {url} as {name} for the keyword {keyword}"))
def kuma_checks(kuma: dict[str, Any], url: str, name: str, keyword: str) -> None:
    key = len(kuma["monitors"]) + 1
    kuma["monitors"].append({"id": key, "name": name, "url": url, "type": MonitorType.KEYWORD, "keyword": keyword})


@pytest.fixture
def keyword_list() -> dict[str, str]:
    return {}


@when(parsers.parse("the keyword list asks {url} for {word}"))
def keyword_list_asks(keyword_list: dict[str, str], url: str, word: str) -> None:
    keyword_list[url] = word


@then(parsers.parse("only {name} gets the keyword {keyword}"))
def only_rekeyed(kuma: dict[str, Any], keyword_list: dict[str, str], name: str, keyword: str) -> None:
    assert rekeyed(keyword_list, kuma["monitors"]) == {key_of(kuma, name): keyword}


@then(parsers.parse("the reader refuses {url} as watched by no keyword check"))
def refused(kuma: dict[str, Any], keyword_list: dict[str, str], url: str) -> None:
    with pytest.raises(ValueError, match=f"no keyword check watches {url}"):
        rekeyed(keyword_list, kuma["monitors"])


@when("the reader loads the keyword list", target_fixture="keywords")
def reader_loads_keywords() -> dict[str, str]:
    return loaded().keywords


@then("every keyword URL is HTTPS and every keyword has a word")
def keywords_sound(keywords: dict[str, str]) -> None:
    assert keywords
    assert all(url.startswith(HTTPS) and word.strip() for url, word in keywords.items())


@then("the reader fetches the monitor list from main on GitHub")
def fetches_main() -> None:
    assert LIST_URL == REPOSITORY + MONITORS_FILE.relative_to(Path(__file__).parents[2]).as_posix()


class SlowKuma(Kuma):
    def __init__(self) -> None:
        self.asked = 0

    def uptime(self) -> dict[int, dict[int, float]]:
        return {1: {24: 1.0, 720: 1.0}}

    def get_heartbeats(self) -> dict[int, list[Any]]:
        self.asked += 1
        return {1: [{"status": BEATS["up"]}]} if self.asked > 1 else {}


@given("Kuma sends the uptime of Sitari before its heartbeats", target_fixture="slow")
def uptime_first(monkeypatch: pytest.MonkeyPatch) -> SlowKuma:
    monkeypatch.setattr("deploy.hosts.uptime.kuma.POLL_SECONDS", 0)
    return SlowKuma()


@when("the reader waits for what Kuma measured", target_fixture="arrived")
def reader_waits(slow: SlowKuma) -> tuple[dict[int, list[Any]], dict[int, dict[int, float]]]:
    return measured(slow, [1])


@then("the reader has the heartbeats and the uptime of Sitari")
def both_arrived(arrived: tuple[dict[int, list[Any]], dict[int, dict[int, float]]]) -> None:
    assert arrived == ({1: [{"status": BEATS["up"]}]}, {1: {24: 1.0, 720: 1.0}})
