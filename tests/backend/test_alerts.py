import asyncio
import hmac
import json
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from loguru import logger
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.pool import QueuePool

from retrospeedlab.addresses import TWITCH_CHANNEL
from retrospeedlab.backend.alerts import gather, twitch_live
from retrospeedlab.backend.alerts.airflow import AirflowTaskState, failed_tasks
from retrospeedlab.backend.alerts.bugsink import BugsinkAlerts
from retrospeedlab.backend.alerts.checks import evaluate
from retrospeedlab.backend.alerts.ci import ci_failures
from retrospeedlab.backend.alerts.crash_loops import crash_loops
from retrospeedlab.backend.alerts.finding import Finding, recovered
from retrospeedlab.backend.alerts.readings import (
    CrashLoop,
    Monitor,
    OverlayReading,
    OverlayReload,
    Readings,
    RelayReading,
    StreamReading,
)
from retrospeedlab.backend.alerts.rules import ALERTS, SETTINGS_FILE, Severity, UptimePage, parse_alerts
from retrospeedlab.backend.alerts.watch import AlertWatch, watch_alerts
from retrospeedlab.backend.config import GITHUB_WEBHOOK_SECRET, STREAM_API_KEY
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.github.signature import PREFIX
from retrospeedlab.backend.hosts.model import HostReport
from retrospeedlab.backend.lakehouse import outbox
from retrospeedlab.backend.lakehouse.lake import LakeTable, Row
from retrospeedlab.backend.lakehouse.outbox import HOST_METRICS, RUNS_LIVE, LakeEvent
from retrospeedlab.backend.live.router import overlay
from retrospeedlab.backend.live.store import LiveStore
from retrospeedlab.backend.main import app
from retrospeedlab.backend.twitch.settings import TwitchSettings

NOW = datetime(2026, 11, 16, 12, 0, tzinfo=UTC)
UPLOAD = {"X-API-Key": "upload-key"}
BUGSINK_API = "https://bugs.example.com/api"
STORE = "https://bugs.example.com/api/12/store/"
BUGSINK = BugsinkAlerts(BUGSINK_API, "token", "https://alerts-key@bugs.example.com/12")
client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_database() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


ON_AIR = OverlayReading(NOW - timedelta(seconds=20), True, 2.0, None)
CALM = Readings(
    now=NOW,
    started=NOW - timedelta(hours=1),
    runner_reported_at=NOW - timedelta(minutes=1),
    search_reported_at=NOW - timedelta(minutes=1),
    runner_paused=False,
    overlays=[ON_AIR],
    stream=StreamReading(None),
    airflow=[],
    quality=[],
    monitors=[Monitor("Website", True, 100.0)],
    lab_costs={NOW.date() - timedelta(days=day): 3.0 for day in range(8)},
    relay=RelayReading(NOW - timedelta(seconds=2), 0, None),
    crash_loops=[CrashLoop("saltskid", 4, 1, NOW - timedelta(hours=3))],
    ci=[],
    twitch_live_at=NOW - timedelta(minutes=1),
)


def readings(**changes: object) -> Readings:
    return replace(CALM, **changes)


def firing(evaluated: dict[str, list[Finding]]) -> dict[str, list[str]]:
    return {rule: [finding.subject for finding in findings] for rule, findings in evaluated.items() if findings}


def test_the_rules_file_parses_with_its_thresholds() -> None:
    assert ALERTS.rules.runner_silent.minutes == 5
    assert ALERTS.rules.stream_lag.minutes == 20
    assert ALERTS.rules.lab_cost_spike.factor == 2
    assert ALERTS.rules.monitor_down.severity is Severity.CRITICAL


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("    factor: 2\n", "    factor: 0.5\n"),
        ("    minutes: 5\n", ""),
        ("    factor: 2\n", "    factor: 2\n    extra: 1\n"),
    ],
)
def test_a_wrong_threshold_is_refused(old: str, new: str) -> None:
    text = SETTINGS_FILE.read_text(encoding="utf-8")
    assert old in text
    with pytest.raises(ValidationError):
        parse_alerts(text.replace(old, new, 1), "https://uptime.example.com")


def test_calm_readings_fire_nothing() -> None:
    assert firing(evaluate(ALERTS.rules, readings())) == {}


def test_the_runner_is_not_silent_while_its_games_report_and_no_game_is_live() -> None:
    quiet_live = readings(runner_reported_at=NOW - timedelta(minutes=30), search_reported_at=NOW - timedelta(minutes=1))
    assert "runner_silent" not in firing(evaluate(ALERTS.rules, quiet_live))


def test_the_stream_is_not_behind_while_no_game_is_live() -> None:
    quiet_live = readings(
        runner_reported_at=NOW - timedelta(minutes=50),
        search_reported_at=NOW - timedelta(minutes=1),
        stream=StreamReading(None),
    )
    assert "stream_lag" not in firing(evaluate(ALERTS.rules, quiet_live))


@pytest.fixture
def outbox_at_now(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(outbox, "utc_now", lambda: NOW)


@pytest.mark.usefixtures("outbox_at_now")
def test_alert_gathering_leaves_pool_connections_free_during_external_reads(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pool = engine.pool
    assert isinstance(pool, QueuePool)
    checkouts: dict[object, int] = {}

    def lake_rows(table: LakeTable) -> list[Row]:
        checkouts[table] = pool.checkedout()
        if table == gather.STREAM_STATUS:
            return [{"lag_seconds": 30.0, "last_event_at": NOW - timedelta(minutes=1)}]
        return []

    def uptime(page: UptimePage) -> list[Monitor]:
        checkouts[page.url] = pool.checkedout()
        return [Monitor("Website", True, 100.0)]

    monkeypatch.setattr(gather, "rows", lake_rows)
    monkeypatch.setattr(gather, "fetch_monitors", uptime)
    with Session(engine) as session:
        session.add(LakeEvent(topic=RUNS_LIVE, key="comet_courier", payload={}, created=NOW))
        session.commit()

    found = gather.Gatherer(ALERTS, LiveStore(tmp_path), overlay, None, NOW)(NOW)

    assert checkouts == {
        gather.STREAM_STATUS: 0,
        gather.PLATFORM_JOBS: 0,
        gather.QUALITY_FAILURES: 0,
        gather.STREAM_QUALITY_FAILURES: 0,
        gather.TRACE_DAILY: 0,
        ALERTS.uptime.url: 0,
    }
    assert found.stream == StreamReading(NOW)
    assert found.monitors == [Monitor("Website", True, 100.0)]
    assert found.twitch_live_at is None


def stream_after_idle(unread: list[timedelta]) -> StreamReading | None:
    idle_since = NOW - timedelta(minutes=110)
    # The last batch before the idle hours read its events 26 min late, and the status keeps that lag.
    status = {"lag_seconds": 1564.3, "last_event_at": idle_since, "updated_at": idle_since + timedelta(seconds=40)}
    with Session(engine) as session:
        for created in [idle_since, *(NOW - unread_for for unread_for in unread)]:
            session.add(LakeEvent(topic=RUNS_LIVE, key="comet_courier", payload={}, created=created))
        session.add(LakeEvent(topic=HOST_METRICS, key="main", payload={}, created=idle_since + timedelta(minutes=1)))
        session.commit()
        return gather.stream_reading(session, [status])


@pytest.mark.usefixtures("outbox_at_now")
def test_the_stream_is_not_behind_when_a_live_run_starts_after_hours_without_one() -> None:
    stream = stream_after_idle([timedelta(minutes=3), timedelta(0)])
    assert "stream_lag" not in firing(evaluate(ALERTS.rules, readings(stream=stream)))


@pytest.mark.usefixtures("outbox_at_now")
def test_the_stream_is_not_behind_while_no_live_event_waits_after_hours_without_one() -> None:
    stream = stream_after_idle([])
    assert "stream_lag" not in firing(evaluate(ALERTS.rules, readings(stream=stream)))


@pytest.mark.usefixtures("outbox_at_now")
def test_the_stream_is_behind_by_its_oldest_unread_live_event() -> None:
    stream = stream_after_idle([timedelta(minutes=25), timedelta(0)])
    [lag] = evaluate(ALERTS.rules, readings(stream=stream))["stream_lag"]
    assert lag.cause == "Spark streaming is 25 min behind the backend's events"


def test_each_rule_fires_past_its_threshold() -> None:
    evaluated = evaluate(
        ALERTS.rules,
        readings(
            runner_reported_at=NOW - timedelta(minutes=6),
            search_reported_at=NOW - timedelta(minutes=6),
            stream=StreamReading(NOW - timedelta(minutes=27)),
            monitors=[Monitor("Website", False, 97.5), Monitor("API", True, 100.0)],
            lab_costs={**{NOW.date() - timedelta(days=day): 2.0 for day in range(1, 8)}, NOW.date(): 4.5},
            relay=RelayReading(NOW - timedelta(seconds=1), 37, NOW - timedelta(minutes=14)),
            overlays=[
                replace(ON_AIR, stale_seconds=240.0, reload=OverlayReload(NOW - timedelta(minutes=4), "picture", 2))
            ],
            crash_loops=[CrashLoop("duskstep", 4, 1, NOW - timedelta(minutes=3))],
            twitch_live_at=NOW - timedelta(minutes=11),
        ),
    )
    assert firing(evaluated) == {
        "stream_offline": ["twitch"],
        "runner_silent": ["runner"],
        "stream_lag": ["stream"],
        "monitor_down": ["Website"],
        "lab_cost_spike": ["tempo"],
        "relay_stopped": ["relay"],
        "stream_reloaded": ["overlay"],
        "search_crash_loop": ["duskstep"],
    }
    assert evaluated["stream_offline"][0].cause == "Twitch has not shown the channel live for 11 min"
    assert evaluated["relay_stopped"][0].cause == "37 outbox events have waited 14 min for the relay"
    assert evaluated["stream_reloaded"][0].cause == (
        "The stream overlay reloaded itself because its picture froze, 2 times in this session"
    )


def test_a_lab_cost_spike_needs_a_full_week_of_history_with_a_nonzero_median() -> None:
    today = NOW.date()
    short = {**{today - timedelta(days=day): 2.0 for day in range(1, 4)}, today: 9.0}
    idle = {**{today - timedelta(days=day): 0.0 for day in range(1, 8)}, today: 3.2}
    assert evaluate(ALERTS.rules, readings(lab_costs=short))["lab_cost_spike"] == []
    assert evaluate(ALERTS.rules, readings(lab_costs=idle))["lab_cost_spike"] == []


def test_a_rule_without_data_is_not_evaluated() -> None:
    evaluated = evaluate(
        ALERTS.rules,
        readings(stream=None, monitors=None, lab_costs={date(2026, 1, 1): 9.0}, twitch_live_at=None),
    )
    assert {"stream_lag", "monitor_down", "lab_cost_spike", "stream_offline"}.isdisjoint(evaluated)


def stream_alerts(**changes: object) -> dict[str, list[str]]:
    evaluated = firing(evaluate(ALERTS.rules, readings(**changes)))
    return {rule: subjects for rule, subjects in evaluated.items() if rule.startswith("stream_")}


def test_a_missing_heartbeat_freezes_the_stream_only_while_a_run_is_live() -> None:
    hidden = replace(ON_AIR, on_air=False)
    old = replace(ON_AIR, received_at=NOW - timedelta(minutes=4))
    assert stream_alerts(overlays=[], started=NOW - timedelta(minutes=2)) == {}
    assert stream_alerts(overlays=[]) == {"stream_frozen": ["overlay"]}
    assert stream_alerts(overlays=[hidden, old]) == {"stream_frozen": ["overlay"]}
    assert stream_alerts(overlays=[old], runner_reported_at=NOW - timedelta(minutes=4)) == {}


def test_the_freshest_on_air_overlay_decides_whether_the_stream_is_frozen() -> None:
    frozen = replace(ON_AIR, stale_seconds=200.0)
    hidden_moving = replace(ON_AIR, on_air=False)
    assert stream_alerts(overlays=[frozen, hidden_moving]) == {"stream_frozen": ["overlay"]}
    assert stream_alerts(overlays=[frozen, ON_AIR]) == {}
    [cause] = [found.cause for found in evaluate(ALERTS.rules, readings(overlays=[frozen]))["stream_frozen"]]
    assert cause == "The stream overlay's picture or live data has not moved for 3 min"
    assert stream_alerts(overlays=[replace(ON_AIR, stale_seconds=170.0)]) == {}


def test_only_a_recent_self_reload_warns() -> None:
    def reloaded(minutes: int) -> OverlayReading:
        return replace(ON_AIR, reload=OverlayReload(NOW - timedelta(minutes=minutes), "data", 1))

    assert stream_alerts(overlays=[reloaded(9)]) == {"stream_reloaded": ["overlay"]}
    assert stream_alerts(overlays=[reloaded(11)]) == {}


def heartbeat(**changes: object) -> dict[str, object]:
    video = {"ready_state": 4, "paused": False, "dropped_frames": 3, "total_frames": 900}
    return {
        "page": "page-1",
        "build": "/assets/index-abc.js",
        "on_air": True,
        "scene": "run",
        "uptime_seconds": 600.0,
        "frame_age_seconds": 1.5,
        "data_age_seconds": 0.8,
        "reloads": 1,
        "reloaded_at": "2026-11-16T11:55:00Z",
        "reload_reason": "picture",
        "heap_mb": 84.2,
        "video": {**video, "stalled": 0, "waiting": 1, "errors": 0},
        **changes,
    }


def test_the_overlay_heartbeat_needs_the_stream_key_and_a_valid_body() -> None:
    sent = client.post("/live/heartbeat", json=heartbeat(), headers={"X-API-Key": STREAM_API_KEY})
    assert sent.status_code == 204
    assert overlay.pages["page-1"].beat.video.waiting == 1
    assert client.post("/live/heartbeat", json=heartbeat(), headers=UPLOAD).status_code == 401
    refused = client.post(
        "/live/heartbeat", json=heartbeat(reload_reason="bored"), headers={"X-API-Key": STREAM_API_KEY}
    )
    assert refused.status_code == 422


TWITCH = TwitchSettings("client", "secret")


def twitch_streams(live: list[dict[str, str]]) -> None:
    respx.post(twitch_live.TOKEN_URL).mock(return_value=httpx.Response(200, json={"access_token": "app-token"}))
    respx.get(twitch_live.STREAMS_URL, params={"user_login": TWITCH_CHANNEL}).mock(
        return_value=httpx.Response(200, json={"data": live})
    )


@respx.mock
def test_the_stream_counts_as_live_only_while_twitch_lists_the_channel(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(gather, "rows", lambda table: [])
    monkeypatch.setattr(gather, "fetch_monitors", lambda page: [])
    gatherer = gather.Gatherer(ALERTS, LiveStore(tmp_path), overlay, TWITCH, NOW - timedelta(hours=1))
    twitch_streams([{"type": "live"}])
    assert gatherer(NOW - timedelta(minutes=20)).twitch_live_at == NOW - timedelta(minutes=20)
    twitch_streams([])
    found = gatherer(NOW)
    assert found.twitch_live_at == NOW - timedelta(minutes=20)
    assert firing(evaluate(ALERTS.rules, found))["stream_offline"] == ["twitch"]


def finding(subject: str) -> Finding:
    return Finding("disk_full", "Disk almost full", subject, Severity.CRITICAL, f"{subject} is full", 90.0, "%")


def test_only_open_alerts_of_evaluated_rules_without_their_signal_recover() -> None:
    open_keys = {("disk_full", "main"), ("disk_full", "kura"), ("stream_lag", "stream")}
    assert recovered(open_keys, {"disk_full": [finding("main")]}) == [("disk_full", "kura")]
    assert recovered(open_keys, {}) == []


def fake_bugsink() -> dict[str, dict]:
    issues: dict[str, dict] = {}

    def store(request: httpx.Request) -> httpx.Response:
        assert request.headers["X-Sentry-Auth"] == "Sentry sentry_key=alerts-key, sentry_version=7"
        event = json.loads(request.content)
        issue = issues.setdefault(event["transaction"], {"id": f"issue-{len(issues)}", "events": []})
        issue |= {"transaction": event["transaction"], "is_resolved": False}
        issue["events"].append(event)
        return httpx.Response(200, json={"id": event["event_id"]})

    def resolve(request: httpx.Request, issue: str) -> httpx.Response:
        [found] = [found for found in issues.values() if found["id"] == issue]
        found["is_resolved"] = True
        return httpx.Response(200, json=found)

    respx.post(STORE).mock(side_effect=store)
    respx.get(f"{BUGSINK_API}/issues/", params={"project": "12"}).mock(
        side_effect=lambda request: httpx.Response(200, json={"results": list(issues.values()), "next": None})
    )
    respx.post(url__regex=rf"{BUGSINK_API}/issues/(?P<issue>[^/]+)/resolve/").mock(side_effect=resolve)
    return issues


@respx.mock
def test_a_firing_rule_is_one_bugsink_issue_resolved_when_it_clears_and_reopened_when_it_fires_again() -> None:
    issues = fake_bugsink()
    hot = readings(monitors=[Monitor("Website", False, 92.0)])
    states = iter([hot, hot, readings(), hot])
    watch = AlertWatch(ALERTS.rules, lambda now: next(states), BUGSINK)

    resolved = []
    for minute in range(4):
        asyncio.run(watch.check(NOW + timedelta(minutes=minute)))
        resolved += [issue["is_resolved"] for issue in issues.values()]

    [issue] = issues.values()
    assert resolved == [False, False, True, False]
    assert len(issue["events"]) == 3
    event = issue["events"][0]
    assert (event["transaction"], event["fingerprint"], event["level"]) == (
        "monitor_down:Website",
        ["monitor_down", "Website"],
        "error",
    )
    assert event["tags"] == {"rule": "monitor_down", "subject": "Website", "severity": "critical"}
    cause = "Uptime Kuma reports Website down, 92.00% up in 24 h"
    assert event["exception"]["values"] == [{"type": "Monitor down", "value": cause}]


@respx.mock
def test_a_rule_whose_data_cannot_be_read_keeps_its_bugsink_issue_open() -> None:
    issues = fake_bugsink()
    down = readings(monitors=[Monitor("Website", False, 97.5)])
    states = iter([down, readings(monitors=None)])
    watch = AlertWatch(ALERTS.rules, lambda now: next(states), BUGSINK)

    asyncio.run(watch.check(NOW))
    asyncio.run(watch.check(NOW))

    [issue] = issues.values()
    assert (issue["transaction"], issue["is_resolved"], len(issue["events"])) == ("monitor_down:Website", False, 1)


class FailingWatch(AlertWatch):
    def __init__(self, error: Exception) -> None:
        self.errors: list[BaseException] = [asyncio.CancelledError(), error]

    async def check(self, now: datetime) -> None:
        raise self.errors.pop()


def test_a_bugsink_gateway_error_is_a_warning_and_a_broken_reading_an_error() -> None:
    bad_gateway = httpx.Response(502, request=httpx.Request("GET", f"{BUGSINK_API}/issues/"))
    gateway = httpx.HTTPStatusError("502 Bad Gateway", request=bad_gateway.request, response=bad_gateway)
    levels = []
    sink = logger.add(lambda message: levels.append(message.record["level"].name), level="WARNING")
    try:
        for error in (gateway, httpx.ConnectError("refused"), KeyError("monitors")):
            with pytest.raises(asyncio.CancelledError):
                asyncio.run(watch_alerts(FailingWatch(error), 0))
    finally:
        logger.remove(sink)

    assert levels == ["WARNING", "WARNING", "ERROR"]


def test_a_lake_gateway_error_is_a_warning_and_a_refused_lake_read_an_error() -> None:
    gateway = OSError(
        "Kernel error -> Generic S3 error: Error performing GET https://lake.example.com/live/stream_status/"
        "_delta_log/_last_checkpoint, after 10 retries - Server returned non-2xx status code: 502 Bad Gateway"
    )
    refused = OSError("Generic S3 error: Server returned non-2xx status code: 403 Forbidden")
    levels = []
    sink = logger.add(lambda message: levels.append(message.record["level"].name), level="WARNING")
    try:
        for error in (gateway, refused):
            with pytest.raises(asyncio.CancelledError):
                asyncio.run(watch_alerts(FailingWatch(error), 0))
    finally:
        logger.remove(sink)

    assert levels == ["WARNING", "ERROR"]


@respx.mock
def test_open_alerts_follow_bugsink_pages_and_skip_resolved_issues() -> None:
    next_page = f"{BUGSINK_API}/issues/?cursor=abc&project=12"
    respx.get(next_page).mock(
        return_value=httpx.Response(
            200,
            json={"results": [{"id": "b", "transaction": "relay_stopped:relay", "is_resolved": False}], "next": None},
        )
    )
    first = [
        {"id": "a", "transaction": "disk_full:main", "is_resolved": False},
        {"id": "c", "transaction": "disk_full:kura", "is_resolved": True},
    ]
    respx.get(f"{BUGSINK_API}/issues/", params={"project": "12"}).mock(
        return_value=httpx.Response(200, json={"results": first, "next": next_page})
    )

    found = asyncio.run(BUGSINK.open_alerts())

    assert found == {("disk_full", "main"): "a", ("relay_stopped", "relay"): "b"}


def test_host_metrics_are_kept_and_published_to_the_lake() -> None:
    metrics = {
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
        "gpus": [
            {
                "index": 0,
                "name": "NVIDIA GeForce RTX 2070",
                "utilization_percent": 6.0,
                "memory_used_bytes": 178,
                "memory_total_bytes": 8192,
                "temperature_celsius": 49.0,
                "power_watts": 34.1,
            }
        ],
    }
    assert client.put("/hosts/mado", json=metrics).status_code == 422
    assert client.put("/hosts/nowhere", json=metrics, headers=UPLOAD).status_code == 404
    assert client.put("/hosts/mado", json=metrics, headers=UPLOAD).status_code == 204
    with Session(engine) as session:
        [report] = session.scalars(select(HostReport))
        [event] = session.scalars(select(LakeEvent).where(LakeEvent.topic == HOST_METRICS))
    assert (report.host, report.measured_at.replace(tzinfo=NOW.tzinfo)) == ("mado", NOW)
    assert event.key == "mado"
    assert (event.payload["disk_percent"], event.payload["cpu_percent"]) == (61.5, 12.5)
    assert event.payload["gpus"][0]["power_watts"] == 34.1


def test_an_airflow_failure_stays_until_the_task_succeeds() -> None:
    report = {"dag": "lakehouse_hourly", "task": "gold", "run_id": "r1", "tries": 2, "error": "boom"}
    report = {**report, "dag_tasks": ["gold"]}
    assert client.post("/alerts/airflow", json={**report, "state": "failed"}, headers=UPLOAD).status_code == 204
    with Session(engine) as session:
        [failure] = failed_tasks(session, {})
    assert (failure.task, failure.tries, failure.error) == ("gold", 2, "boom")
    success = {**report, "run_id": "r2", "state": "success", "tries": 1, "error": None}
    assert client.post("/alerts/airflow", json=success, headers=UPLOAD).status_code == 204
    with Session(engine) as session:
        assert failed_tasks(session, {}) == []


def test_a_task_the_dag_no_longer_has_stops_failing() -> None:
    gone = {"dag": "lakehouse_hourly", "task": "platform", "run_id": "r1", "state": "failed", "tries": 2}
    gone = {**gone, "error": "boom"}
    other_dag = {**gone, "dag": "lakehouse_nightly", "state": "success", "error": None}
    for report in (gone, other_dag):
        payload = {**report, "dag_tasks": ["gold", "platform"]}
        assert client.post("/alerts/airflow", json=payload, headers=UPLOAD).status_code == 204
    success = {**gone, "task": "gold", "run_id": "r2", "state": "success", "tries": 1, "error": None}
    assert client.post("/alerts/airflow", json={**success, "dag_tasks": ["gold"]}, headers=UPLOAD).status_code == 204
    with Session(engine) as session:
        assert failed_tasks(session, {}) == []
        kept = session.scalars(select(AirflowTaskState.dag).where(AirflowTaskState.task == "platform")).all()
    assert kept == ["lakehouse_nightly"]


def test_the_relay_counts_the_events_it_has_not_taken() -> None:
    client.get("/lakehouse/events", params={"after": 0, "limit": 10}, headers=UPLOAD).raise_for_status()
    with Session(engine) as session:
        outbox.publish(session, HOST_METRICS, "main", {"host": "main"})
        waiting, oldest = outbox.relay_polls.waiting(session)
    assert waiting == 1
    assert oldest is not None


def test_a_search_crash_loop_the_runner_reports_raises_an_alert_for_its_game() -> None:
    report = {"game": "duskstep", "stops": 4, "exit_code": 1}
    assert client.post("/alerts/search-crash-loop", json=report, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.post("/alerts/search-crash-loop", json={**report, "game": "../x"}, headers=UPLOAD).status_code == 422
    assert client.post("/alerts/search-crash-loop", json=report, headers=UPLOAD).status_code == 204
    [loop] = crash_loops.reported()
    evaluated = evaluate(ALERTS.rules, readings(now=loop.at, crash_loops=[loop]))
    assert evaluated["search_crash_loop"][0].cause == (
        "The duskstep search stopped 4 times in one turn, last with exit code 1, and waits for its next turn"
    )


JOBS_URL = "https://api.github.com/repos/RetroSpeedLab/retro-speedlab-core/actions/runs/7/jobs"


def workflow_run(conclusion: str, branch: str, event: str = "push") -> dict[str, object]:
    return {
        "action": "completed",
        "repository": {"name": "retro-speedlab-core"},
        "workflow_run": {
            "name": "CI",
            "head_branch": branch,
            "event": event,
            "conclusion": conclusion,
            "jobs_url": JOBS_URL,
            "html_url": "https://github.com/RetroSpeedLab/retro-speedlab-core/actions/runs/7",
        },
    }


def deliver(event: str, payload: dict[str, object]) -> int:
    body = json.dumps(payload).encode()
    signature = PREFIX + hmac.new(GITHUB_WEBHOOK_SECRET.encode(), body, sha256).hexdigest()
    headers = {"X-GitHub-Event": event, "X-Hub-Signature-256": signature, "Content-Type": "application/json"}
    return client.post("/github/webhook", content=body, headers=headers).status_code


def ci_readings(now: datetime) -> Readings:
    with Session(engine) as session:
        return readings(now=now, ci=ci_failures(session))


@respx.mock
def test_failing_ci_on_main_opens_one_alert_per_repository_until_main_is_green() -> None:
    respx.get(JOBS_URL).mock(
        return_value=httpx.Response(
            200, json={"jobs": [{"name": "tests", "conclusion": "failure"}, {"name": "lint", "conclusion": "success"}]}
        )
    )
    issues = fake_bugsink()
    watch = AlertWatch(ALERTS.rules, ci_readings, BUGSINK)

    assert deliver("workflow_run", workflow_run("failure", "feature")) == 204
    asyncio.run(watch.check(NOW))
    assert issues == {}
    assert deliver("workflow_run", workflow_run("failure", "main")) == 204
    asyncio.run(watch.check(NOW))
    asyncio.run(watch.check(NOW))
    [issue] = issues.values()
    assert issue["transaction"] == "ci_failed:retro-speedlab-core"
    [alert] = issue["events"][0]["exception"]["values"]
    assert alert["type"] == "CI failing on main"
    assert "retro-speedlab-core: CI: tests https://github.com/" in alert["value"]
    assert deliver("workflow_run", workflow_run("cancelled", "main")) == 204
    asyncio.run(watch.check(NOW))
    assert not issue["is_resolved"]
    assert deliver("workflow_run", workflow_run("success", "main")) == 204
    asyncio.run(watch.check(NOW))
    assert issue["is_resolved"]


@respx.mock
def test_a_failed_dependabot_update_on_main_is_not_ci_failing_on_main() -> None:
    respx.get(JOBS_URL).mock(
        return_value=httpx.Response(200, json={"jobs": [{"name": "Dependabot", "conclusion": "failure"}]})
    )
    issues = fake_bugsink()
    watch = AlertWatch(ALERTS.rules, ci_readings, BUGSINK)

    assert deliver("workflow_run", workflow_run("failure", "main", "dynamic")) == 204
    asyncio.run(watch.check(NOW))
    assert issues == {}
