from datetime import datetime
from typing import Literal

import msgspec


class LakeTable(msgspec.Struct, frozen=True):
    table: str
    layer: str
    store: str
    rows: int
    bytes: int


class SinceYesterday(msgspec.Struct, frozen=True):
    table: str
    rows_before: int
    rows_now: int


class DagRun(msgspec.Struct, frozen=True):
    dag: str
    started_at: datetime
    seconds: float
    status: str
    jobs: int


class StreamStatus(msgspec.Struct, frozen=True):
    events_per_minute: float
    lag_seconds: float
    lag_max_seconds: float
    last_event_at: datetime


class SourceStatus(msgspec.Struct, frozen=True):
    source: str
    stream: str
    last_ingest_at: datetime
    last_records: int
    total_records: int


class SourceNumber(msgspec.Struct, frozen=True):
    source: str
    metric: str
    label: str
    value: float
    unit: str
    window: str


class Platform(msgspec.Struct, frozen=True):
    tables: list[LakeTable]
    since_yesterday: list[SinceYesterday]
    dag_runs: list[DagRun]
    stream: StreamStatus | None
    sources: list[SourceStatus]
    source_numbers: list[SourceNumber]


class EstimatedMetric(msgspec.Struct, frozen=True):
    metric: str
    control_n: int
    treatment_n: int
    enough: bool
    control_estimate: float | None
    treatment_estimate: float | None
    ci_lower: float | None
    ci_upper: float | None
    confidence: float | None
    p_value: float | None
    verdict: str


class ExperimentMetric(EstimatedMetric, frozen=True):
    holm_p: float | None


class LabExperiment(msgspec.Struct, frozen=True):
    game: str
    changed_at: datetime
    metrics: list[ExperimentMetric]


class Supporter(msgspec.Struct, frozen=True):
    name: str
    message: str | None
    kind: str
    at: datetime


class Supporters(msgspec.Struct, frozen=True):
    payments: int
    supporters: list[Supporter]


class PromotionVariant(msgspec.Struct, frozen=True):
    channel: str
    kind: str
    variant: int
    drafts: int
    views_per_dollar: float | None
    views_lower: float | None
    views_upper: float | None
    likes_per_dollar: float | None
    likes_lower: float | None
    likes_upper: float | None


class PromotionDimension(msgspec.Struct, frozen=True):
    dimension: str
    value: str
    posts: float
    per_post: float
    lower: float
    upper: float
    share: float


class EngagementExperiment(msgspec.Struct, frozen=True):
    experiment: str
    metric: str
    control: str
    treatment: str
    control_n: int
    treatment_n: int
    control_estimate: float | None
    treatment_estimate: float | None
    effect: float | None
    ci_lower: float | None
    ci_upper: float | None
    confidence: float | None
    verdict: str


class PlannedExperiment(msgspec.Struct, frozen=True):
    experiment: str
    surface: Literal["site", "music", "stream"]
    status: str
    metric: str
    exposures_per_week: float
    gathered_per_arm: int
    needed_per_arm: int | None
    weeks_to_decision: float | None


class Engagement(msgspec.Struct, frozen=True):
    experiments: list[EngagementExperiment]
    plan: list[PlannedExperiment]


class LabTraceRun(msgspec.Struct, frozen=True):
    game: str
    outcome: str
    started_at: datetime
    rounds: int
    minutes: float
    cost_usd: float
    tool_calls: int
    input_tokens: int
    output_tokens: int


class LabTraces(msgspec.Struct, frozen=True):
    runs: list[LabTraceRun]


class LabRunSummary(msgspec.Struct, frozen=True):
    outcome: str
    cost_usd: float
    minutes: float
    turns: int
    tool_errors: int


class GameRun(msgspec.Struct, frozen=True):
    won: bool
    seconds: float


class Game(msgspec.Struct, frozen=True):
    slug: str
    title: str
    run: GameRun | None


class BackendNumbers(msgspec.Struct, frozen=True):
    up_since: str
    requests: int
    median_response_ms: float | None
    live_updates: int
    movie_parts: int


class LabNumbers(msgspec.Struct, frozen=True):
    games: int
    lab_runs: int
    lab_runs_this_week: int
    started_at: str | None
    latest_lab_run_at: str | None


class MaintainerNumbers(msgspec.Struct, frozen=True):
    runs: int
    runs_this_week: int
    pull_requests: int
    resolved_issues: int
    latest_run_at: str | None


class TechStack(msgspec.Struct, frozen=True):
    module: str
    numbers: list[SourceNumber]
    backend: BackendNumbers
    lab: LabNumbers
    maintainer: MaintainerNumbers
