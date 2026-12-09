from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True, slots=True)
class StreamReading:
    lag_seconds: float
    unread_since: datetime | None


@dataclass(frozen=True, slots=True)
class TaskFailure:
    dag: str
    task: str
    tries: int
    error: str


@dataclass(frozen=True, slots=True)
class QualityFailure:
    table: str
    failed: int
    checks: int
    checked_at: datetime


@dataclass(frozen=True, slots=True)
class HostReading:
    host: str
    measured_at: datetime


@dataclass(frozen=True, slots=True)
class Monitor:
    name: str
    up: bool
    uptime_percent: float


@dataclass(frozen=True, slots=True)
class RelayReading:
    polled_at: datetime
    waiting: int
    oldest_waiting_at: datetime | None


@dataclass(frozen=True, slots=True)
class OverlayReload:
    at: datetime
    reason: str
    count: int


@dataclass(frozen=True, slots=True)
class OverlayReading:
    received_at: datetime
    on_air: bool
    stale_seconds: float
    reload: OverlayReload | None


@dataclass(frozen=True, slots=True)
class CrashLoop:
    game: str
    stops: int
    exit_code: int
    at: datetime


@dataclass(frozen=True, slots=True)
class CiFailure:
    repository: str
    workflow: str
    jobs: list[str]
    url: str


@dataclass(frozen=True, slots=True)
class Readings:
    now: datetime
    started: datetime
    runner_reported_at: datetime
    search_reported_at: datetime
    overlays: list[OverlayReading]
    stream: StreamReading | None
    airflow: list[TaskFailure]
    quality: list[QualityFailure]
    hosts: list[HostReading]
    monitors: list[Monitor] | None
    lab_costs: dict[date, float] | None
    relay: RelayReading
    crash_loops: list[CrashLoop]
    ci: list[CiFailure]
    twitch_live_at: datetime | None
