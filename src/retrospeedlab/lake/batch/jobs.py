from collections.abc import Callable
from datetime import UTC, datetime
from itertools import takewhile

from loguru import logger
from pyspark.sql import SparkSession

from retrospeedlab.lake.ask.job import export_ask
from retrospeedlab.lake.bandit.allocation import build_allocation
from retrospeedlab.lake.bandit.holdout import build_bandit_comparison
from retrospeedlab.lake.batch.api import ingest_api_hourly, ingest_api_nightly
from retrospeedlab.lake.batch.gold import build_gold
from retrospeedlab.lake.batch.maintenance import BUDGET, compact_small_files, maintain
from retrospeedlab.lake.batch.platform import JobRun, build_platform, record_job
from retrospeedlab.lake.batch.silver import build_silver
from retrospeedlab.lake.engagement.catalog import ENGAGEMENT_TABLES
from retrospeedlab.lake.engagement.jobs import (
    build_community,
    build_engagement,
    build_engagement_experiments,
    engagement_sources,
)
from retrospeedlab.lake.experiments.job import build_experiments
from retrospeedlab.lake.lake.catalog import CORE_TABLES, MINING_TABLES, QUALITY_REPORTS, STREAM_QUALITY_REPORTS, Table
from retrospeedlab.lake.lineage import observed
from retrospeedlab.lake.lineage.graph import build_lineage, record_job_lineage
from retrospeedlab.lake.mining.build import build_mining_gold
from retrospeedlab.lake.mining.records import mine_records
from retrospeedlab.lake.mining.verify import verify_replays
from retrospeedlab.lake.promotion.preferences import build_promotion_preferences
from retrospeedlab.lake.promotion.roi import build_promotion_roi
from retrospeedlab.lake.quality.gate import Gate, batch_gate
from retrospeedlab.lake.results.job import export_experiments
from retrospeedlab.lake.settings import Settings
from retrospeedlab.lake.sources.catalog import SOURCE_TABLES
from retrospeedlab.lake.sources.job import ingest_sources
from retrospeedlab.lake.sources.record import Source
from retrospeedlab.lake.sources.registry import hourly_sources, nightly_sources
from retrospeedlab.lake.tracking.catalog import TRACKING_TABLES
from retrospeedlab.lake.tracking.job import load_tracking
from retrospeedlab.lake.videos.mirror import mirror_videos

Job = Callable[[SparkSession, Settings, Gate], int]
ALL_TABLES: tuple[Table, ...] = CORE_TABLES + MINING_TABLES + SOURCE_TABLES + ENGAGEMENT_TABLES + TRACKING_TABLES
SUCCESS = "success"
FAILED = "failed"
ERROR_LENGTH = 500
CAUSED_BY = "Caused by: "
FRAME = "at "
CIRCULAR = "[CIRCULAR REFERENCE: "


def now() -> datetime:
    return datetime.now(UTC)


def root_cause(error: Exception) -> str:
    # Stages that fail together print their causes indented under the wrapper's suppressed errors.
    lines = [line.strip() for line in str(error).splitlines()]
    # A cause chain that loops back ends in a marker that repeats an outer wrapper, not the root error.
    causes = [
        index
        for index, line in enumerate(lines)
        if line.startswith(CAUSED_BY) and not line.removeprefix(CAUSED_BY).startswith(CIRCULAR)
    ]
    if not causes:
        return str(error)
    # Spark's wrappers fill the recorded characters; the last cause and the frames that threw it say what failed.
    cause = lines[causes[-1]].removeprefix(CAUSED_BY)
    frames = takewhile(lambda line: line.startswith(FRAME), lines[causes[-1] + 1 :])
    return " ".join([cause, *frames])


def configured_sources(settings: Settings) -> list[Source]:
    return [*nightly_sources(settings), *engagement_sources(settings)]


def sources_hourly(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return ingest_sources(spark, settings.lake, gate, hourly_sources(settings), configured_sources(settings), now())


def sources_nightly(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return ingest_sources(spark, settings.lake, gate, nightly_sources(settings), configured_sources(settings), now())


def tracking_hourly(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return load_tracking(spark, settings, gate, now())


def silver(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return build_silver(spark, settings.lake, gate)


def gold(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    moment = now()
    built = (
        build_gold(spark, settings.lake, gate, moment)
        + build_promotion_roi(spark, settings.lake, gate, moment)
        + build_promotion_preferences(spark, settings.lake, gate, moment)
    )
    compact_small_files(spark, QUALITY_REPORTS, settings.lake)
    compact_small_files(spark, STREAM_QUALITY_REPORTS, settings.lake)
    return built


def lab_experiments(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return build_experiments(spark, settings.lake, gate, now())


def search_allocation(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return build_allocation(spark, settings.lake, settings.bandit, gate, now())


def search_bandit(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return build_bandit_comparison(spark, settings.lake, gate, now())


def engagement_hourly(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return build_engagement(spark, settings, gate, now())


def engagement_nightly(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return build_engagement_experiments(spark, settings, gate, now()) + build_community(spark, settings, gate)


def experiments_export(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return export_experiments(spark, settings, now())


def platform(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    moment = now()
    return build_platform(spark, ALL_TABLES, settings.lake, gate, moment) + build_lineage(spark, settings, gate, moment)


def maintenance(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    return maintain(spark, ALL_TABLES, settings.lake, gate, now(), BUDGET)


JOBS: dict[str, Job] = {
    "api-hourly": ingest_api_hourly,
    "api-nightly": ingest_api_nightly,
    "sources-hourly": sources_hourly,
    "sources-nightly": sources_nightly,
    "tracking-hourly": tracking_hourly,
    "silver": silver,
    "gold": gold,
    "experiments": lab_experiments,
    "search-allocation": search_allocation,
    "search-bandit": search_bandit,
    "videos-nightly": mirror_videos,
    "engagement-hourly": engagement_hourly,
    "engagement-nightly": engagement_nightly,
    "experiments-export": experiments_export,
    "ask-export": export_ask,
    "platform": platform,
    "maintenance": maintenance,
    "mine-records": mine_records,
    "verify-replays": verify_replays,
    "mining-gold": build_mining_gold,
}


def run_job(spark: SparkSession, settings: Settings, name: str, dag: str, run_id: str) -> None:
    if name not in JOBS:
        raise ValueError(f"No job is called {name}; the jobs are {', '.join(JOBS)}")
    started_at = now()
    observed.clear()
    gate = batch_gate(f"{dag}/{run_id}/{name}")
    try:
        rows = JOBS[name](spark, settings, gate)
    except Exception as error:
        gate.flush(spark, settings.lake)
        failure = JobRun(dag, run_id, name, started_at, now(), FAILED, 0, root_cause(error)[:ERROR_LENGTH])
        record_job(spark, settings.lake, gate, failure)
        record_job_lineage(spark, settings, gate, dag, run_id, name, True, failure.finished_at)
        raise
    gate.flush(spark, settings.lake)
    finished_at = now()
    record_job(spark, settings.lake, gate, JobRun(dag, run_id, name, started_at, finished_at, SUCCESS, rows, None))
    record_job_lineage(spark, settings, gate, dag, run_id, name, False, finished_at)
    logger.info(f"{name} wrote {rows} rows in {(now() - started_at).total_seconds():.1f} s")
