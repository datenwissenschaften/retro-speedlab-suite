from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from ..database import as_utc, engine
from ..games.runs import latest_report
from ..hosts.inventory import OFFLINE_AFTER, HostApps
from ..lakehouse.lake import (
    PLATFORM_JOBS,
    QUALITY_FAILURES,
    STREAM_QUALITY_FAILURES,
    STREAM_STATUS,
    TRACE_DAILY,
    Row,
    rows,
)
from ..lakehouse.outbox import RUNS_LIVE, oldest_after, relay_polls
from ..live.overlay import OverlayBoard, Received
from ..live.store import SNAPSHOT, LiveStore
from ..twitch.settings import TwitchSettings
from .airflow import failed_tasks
from .ci import ci_failures
from .crash_loops import crash_loops
from .readings import (
    OverlayReading,
    OverlayReload,
    QualityFailure,
    Readings,
    RelayReading,
    StreamReading,
)
from .rules import AlertSettings
from .twitch_live import channel_live
from .uptime import fetch_monitors

SPEEDRUN = "speedrun"
UPDATED_AT = "updated_at"
FAILED = "failed"
QUALITY_WINDOW = timedelta(days=1)
RUNNER_HOST = "kamado"
RUNNER_APP = "retro-speedlab-runner"


def runner_reported_at(store: LiveStore, started: datetime) -> datetime:
    if SNAPSHOT not in store.documents or SPEEDRUN not in store.metadata():
        return started
    return datetime.fromisoformat(store.metadata()[SPEEDRUN][UPDATED_AT])


# Dokku keeps no container of an app scaled to 0, and a switched-off GPU server is the server silence watch's alert
def runner_paused(session: Session, now: datetime) -> bool:
    report = session.get(HostApps, RUNNER_HOST)
    if report is None:
        return False
    if now - as_utc(report.received_at) >= OFFLINE_AFTER:
        return True
    return not any(app["name"] == RUNNER_APP and app["processes"] for app in report.apps)


def stream_reading(session: Session, found: list[Row]) -> StreamReading | None:
    if not found:
        return None
    return StreamReading(oldest_after(session, RUNS_LIVE, found[0]["last_event_at"]))


def job_errors() -> dict[tuple[str, str, str], str]:
    return {
        (row["dag"], row["run_id"], row["job"]): row["error"]
        for row in rows(PLATFORM_JOBS)
        if row["status"] == FAILED and row["error"] is not None
    }


def quality_failures(now: datetime) -> list[QualityFailure]:
    return [
        QualityFailure(row["table"], row["failed"], row["checks"], row["checked_at"])
        for row in [*rows(QUALITY_FAILURES), *rows(STREAM_QUALITY_FAILURES)]
        if row["checked_at"] >= now - QUALITY_WINDOW
    ]


def lab_cost_days() -> dict[date, float] | None:
    found = rows(TRACE_DAILY)
    return None if not found else {row["date"]: row["cost_usd"] for row in found}


def relay_reading(session: Session) -> RelayReading:
    waiting, oldest = relay_polls.waiting(session)
    return RelayReading(relay_polls.at, waiting, None if oldest is None else as_utc(oldest))


def overlay_reading(received: Received) -> OverlayReading:
    beat = received.beat
    reload = (
        None
        if beat.reloaded_at is None or beat.reload_reason is None
        else OverlayReload(beat.reloaded_at, beat.reload_reason, beat.reloads)
    )
    stale = max(beat.frame_age_seconds, beat.data_age_seconds)
    return OverlayReading(received.at, beat.on_air, stale, reload)


class Gatherer:
    def __init__(
        self,
        settings: AlertSettings,
        store: LiveStore,
        overlay: OverlayBoard,
        twitch: TwitchSettings | None,
        started: datetime,
    ) -> None:
        self.settings = settings
        self.store = store
        self.overlay = overlay
        self.twitch = twitch
        overlay.twitch_live_at = None if twitch is None else started
        self.started = started

    def __call__(self, now: datetime) -> Readings:
        stream_status = rows(STREAM_STATUS)
        errors = job_errors()
        quality = quality_failures(now)
        monitors = fetch_monitors(self.settings.uptime)
        lab_costs = lab_cost_days()
        if self.twitch is not None and channel_live(self.twitch):
            self.overlay.twitch_live_at = now
        live = runner_reported_at(self.store, self.started)
        with Session(engine) as session:
            search = latest_report(session, live)
            paused = runner_paused(session, now)
            stream = stream_reading(session, stream_status)
            airflow = failed_tasks(session, errors)
            relay = relay_reading(session)
            ci = ci_failures(session)
        return Readings(
            now=now,
            started=self.started,
            runner_reported_at=live,
            search_reported_at=search,
            runner_paused=paused,
            overlays=[overlay_reading(received) for received in self.overlay.received()],
            stream=stream,
            airflow=airflow,
            quality=quality,
            monitors=monitors,
            lab_costs=lab_costs,
            relay=relay,
            crash_loops=crash_loops.reported(),
            ci=ci,
            twitch_live_at=self.overlay.twitch_live_at,
        )
