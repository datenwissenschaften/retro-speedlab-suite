from datetime import datetime
from itertools import groupby
from typing import Literal

from pydantic import BaseModel

from retrospeedlab.addresses import SUITE_URL

from ..database import utc_now
from .lake import (
    BOARD_HISTORY,
    CHAT_PULSE,
    GAME_PLAYS,
    GAME_RUNS,
    GAME_SUMMARY,
    GAMES,
    HIGHSCORES,
    HUMAN_DROPOFF,
    HUMANS_VS_AI,
    ITCH_PLAYS,
    LAB_EXPERIMENTS,
    LAB_STATUS,
    LEVEL_HISTORY,
    LEVEL_SEGMENTS,
    LINEAGE_EDGES,
    LINEAGE_NODES,
    LIVE_RUN,
    MINING_SUMMARY,
    PLATFORM_JOBS,
    PLATFORM_TABLES,
    POLICY_PULSE,
    POSITION_HEATMAP,
    RAM_HEATMAP,
    REPORTS,
    SEARCH_PULSE,
    SOURCE_NUMBERS,
    SOURCES_STATUS,
    SPLIT_COMPARISON,
    STREAM_STATUS,
    VERIFICATION_STATS,
    LakeTable,
    Row,
    a_day_before,
    rows,
    rows_as_of,
)

JOBS = 30
DAG_RUNS = 10
FAILED = "failed"
SUCCESS = "success"
Page = Literal["home", "progress", "data"]


class TableStats(BaseModel):
    table: str
    layer: str
    store: str
    rows: int
    bytes: int
    files: int
    version: int
    modified_at: datetime
    measured_at: datetime


class SinceYesterday(BaseModel):
    table: str
    versions: int
    rows_before: int
    rows_now: int


class JobRun(BaseModel):
    dag: str
    run_id: str
    job: str
    started_at: datetime
    finished_at: datetime
    seconds: float
    status: str
    rows: int


class DagRun(BaseModel):
    dag: str
    run_id: str
    started_at: datetime
    finished_at: datetime
    seconds: float
    status: str
    jobs: int


class StreamStatus(BaseModel):
    events_per_minute: int
    lag_seconds: float
    lag_max_seconds: float
    last_event_at: datetime
    updated_at: datetime


class SourceStatus(BaseModel):
    source: str
    stream: str
    last_ingest_at: datetime
    last_records: int
    total_records: int


class SourceNumber(BaseModel):
    source: str
    metric: str
    label: str
    value: float
    unit: str
    window: str
    computed_at: datetime


class LineageNode(BaseModel):
    node: str
    kind: str


class LineageEdge(BaseModel):
    source: str
    target: str
    job: str
    last_run_at: datetime


class Lineage(BaseModel):
    page: Page
    value: str
    endpoint: str
    table: str


class Platform(BaseModel):
    repository: str
    tables: list[TableStats]
    since_yesterday: list[SinceYesterday]
    jobs: list[JobRun]
    dag_runs: list[DagRun]
    stream: StreamStatus | None
    sources: list[SourceStatus]
    source_numbers: list[SourceNumber]
    lineage: list[Lineage]
    lineage_nodes: list[LineageNode]
    lineage_edges: list[LineageEdge]


def tables(*names: LakeTable) -> str:
    return ", ".join(name.full_name for name in names)


LINEAGE = [
    Lineage(page="home", value="The run so far", endpoint="/live/speedrun", table=tables(LIVE_RUN)),
    Lineage(
        page="home",
        value="Humans vs the AI",
        endpoint="/highscores",
        table=tables(GAMES, GAME_RUNS, HIGHSCORES, GAME_PLAYS, ITCH_PLAYS),
    ),
    Lineage(page="home", value="Latest lab report", endpoint="/games/{slug}/reports", table=tables(REPORTS)),
    Lineage(page="home", value="Spark numbers", endpoint="/lakehouse/insights", table=tables(GAME_SUMMARY)),
    Lineage(page="progress", value="Gold numbers", endpoint="/lakehouse/insights/{slug}", table=tables(GAME_SUMMARY)),
    Lineage(
        page="progress",
        value="The search right now",
        endpoint="/lakehouse/live",
        table=tables(SEARCH_PULSE, POLICY_PULSE, LAB_STATUS),
    ),
    Lineage(
        page="progress",
        value="Lab changes as experiments",
        endpoint="/lakehouse/experiments/{slug}",
        table=tables(LAB_EXPERIMENTS),
    ),
    Lineage(page="data", value="Chat", endpoint="/lakehouse/live", table=tables(CHAT_PULSE)),
    Lineage(page="data", value="Lab experiments", endpoint="/lakehouse/experiments", table=tables(LAB_EXPERIMENTS)),
    Lineage(
        page="progress",
        value="Where the time goes",
        endpoint="/lakehouse/mining/{slug}",
        table=tables(MINING_SUMMARY, LEVEL_SEGMENTS, LEVEL_HISTORY, POSITION_HEATMAP, RAM_HEATMAP),
    ),
    Lineage(
        page="progress",
        value="Humans vs the AI",
        endpoint="/lakehouse/humans/{slug}",
        table=tables(BOARD_HISTORY, HUMANS_VS_AI, SPLIT_COMPARISON, VERIFICATION_STATS),
    ),
    Lineage(
        page="progress",
        value="Where humans give up",
        endpoint="/lakehouse/dropoff/{slug}",
        table=tables(HUMAN_DROPOFF),
    ),
    Lineage(
        page="home", value="Replays verified", endpoint="/lakehouse/verification", table=tables(VERIFICATION_STATS)
    ),
    Lineage(page="data", value="Tables", endpoint="/lakehouse/platform", table=tables(PLATFORM_TABLES)),
    Lineage(page="data", value="Airflow runs", endpoint="/lakehouse/platform", table=tables(PLATFORM_JOBS)),
    Lineage(page="data", value="Stream", endpoint="/lakehouse/platform", table=tables(STREAM_STATUS)),
    Lineage(page="data", value="Sources", endpoint="/lakehouse/platform", table=tables(SOURCES_STATUS, SOURCE_NUMBERS)),
    Lineage(
        page="data",
        value="Lineage",
        endpoint="/lakehouse/platform",
        table=tables(LINEAGE_NODES, LINEAGE_EDGES),
    ),
]


def job_run(row: Row) -> JobRun:
    seconds = (row["finished_at"] - row["started_at"]).total_seconds()
    fields = ("dag", "run_id", "job", "started_at", "finished_at", "status", "rows")
    return JobRun(**{field: row[field] for field in fields}, seconds=seconds)


def dag_run(runs: list[JobRun]) -> DagRun:
    started = min(run.started_at for run in runs)
    finished = max(run.finished_at for run in runs)
    return DagRun(
        dag=runs[0].dag,
        run_id=runs[0].run_id,
        started_at=started,
        finished_at=finished,
        seconds=(finished - started).total_seconds(),
        status=FAILED if any(run.status == FAILED for run in runs) else SUCCESS,
        jobs=len(runs),
    )


def dag_runs(jobs: list[JobRun]) -> list[DagRun]:
    ordered = sorted(jobs, key=lambda job: (job.dag, job.run_id))
    grouped = [dag_run(list(runs)) for _, runs in groupby(ordered, key=lambda job: (job.dag, job.run_id))]
    return sorted(grouped, key=lambda run: run.started_at, reverse=True)[:DAG_RUNS]


def since_yesterday(now: list[TableStats]) -> list[SinceYesterday]:
    before = rows_as_of(PLATFORM_TABLES, a_day_before(utc_now()))
    if before is None:
        return []
    then = {row["table"]: row for row in before}
    return [
        SinceYesterday(
            table=table.table,
            versions=table.version - then[table.table]["version"],
            rows_before=then[table.table]["rows"],
            rows_now=table.rows,
        )
        for table in now
        if table.table in then
    ]


def stream_status() -> StreamStatus | None:
    found = rows(STREAM_STATUS)
    fields = ("events_per_minute", "lag_seconds", "lag_max_seconds", "last_event_at", "updated_at")
    return None if not found else StreamStatus(**{field: found[0][field] for field in fields})


def platform() -> Platform:
    stats = sorted((TableStats(**row) for row in rows(PLATFORM_TABLES)), key=lambda table: table.table)
    jobs = sorted((job_run(row) for row in rows(PLATFORM_JOBS)), key=lambda job: job.started_at, reverse=True)
    source_fields = ("source", "stream", "last_ingest_at", "last_records", "total_records")
    return Platform(
        repository=SUITE_URL,
        tables=stats,
        since_yesterday=since_yesterday(stats),
        jobs=jobs[:JOBS],
        dag_runs=dag_runs(jobs),
        stream=stream_status(),
        sources=[SourceStatus(**{field: row[field] for field in source_fields}) for row in rows(SOURCES_STATUS)],
        source_numbers=[SourceNumber(**row) for row in rows(SOURCE_NUMBERS)],
        lineage=LINEAGE,
        lineage_nodes=[LineageNode(**row) for row in sorted(rows(LINEAGE_NODES), key=lambda row: row["node"])],
        lineage_edges=[
            LineageEdge(**row) for row in sorted(rows(LINEAGE_EDGES), key=lambda row: (row["target"], row["source"]))
        ],
    )
