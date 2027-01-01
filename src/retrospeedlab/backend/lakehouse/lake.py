from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Lock
from typing import Any

from cachetools import TTLCache
from deltalake import DeltaTable
from deltalake.exceptions import DeltaError, TableNotFoundError
from loguru import logger
from pydantic import BaseModel

from ..config import LAKE_STORAGE, LAKE_URL

LIVE_SECONDS = 30
SERVED_SECONDS = 30
TABLES = 64
MILLISECONDS = 1000

Row = dict[str, Any]


# An OSError, so the background loops that already expect lake errors keep catching it.
class LakeUnavailable(OSError):
    pass


@dataclass(frozen=True, slots=True)
class LakeTable:
    layer: str
    name: str

    @property
    def full_name(self) -> str:
        return f"{self.layer}.{self.name}"

    @property
    def uri(self) -> str:
        return f"{LAKE_URL}/{self.layer}/{self.name}"


LIVE_RUN = LakeTable("live", "live_run")
STREAM_STATUS = LakeTable("live", "stream_status")
SEARCH_PULSE = LakeTable("live", "search_pulse")
POLICY_PULSE = LakeTable("live", "policy_pulse")
LAB_STATUS = LakeTable("live", "lab_status")
CHAT_PULSE = LakeTable("live", "chat_pulse")
GAMES = LakeTable("silver", "games")
GAME_RUNS = LakeTable("silver", "game_runs")
REPORTS = LakeTable("silver", "reports")
HIGHSCORES = LakeTable("silver", "highscores")
LEVEL_RUNS = LakeTable("silver", "level_runs")
DONATIONS = LakeTable("silver", "donations")
SUPPORTER_COUNTS = LakeTable("gold", "supporter_counts")
GAME_SUMMARY = LakeTable("gold", "game_summary")
IMPROVEMENT = LakeTable("gold", "improvement_curve")
PLATFORM_TABLES = LakeTable("gold", "platform_tables")
PLATFORM_JOBS = LakeTable("gold", "platform_jobs")
SOURCES_STATUS = LakeTable("gold", "sources_status")
SOURCE_NUMBERS = LakeTable("gold", "source_numbers")
QUALITY_FAILURES = LakeTable("gold", "quality_failures")
STREAM_QUALITY_FAILURES = LakeTable("gold", "stream_quality_failures")
TRACE_DAILY = LakeTable("silver", "trace_daily")
LAB_EXPERIMENTS = LakeTable("gold", "lab_experiments")
SEARCH_ALLOCATION = LakeTable("gold", "search_allocation")
SEARCH_BANDIT = LakeTable("gold", "search_bandit")
LEVEL_SEGMENTS = LakeTable("gold", "level_segments")
LEVEL_HISTORY = LakeTable("gold", "level_history")
POSITION_HEATMAP = LakeTable("gold", "position_heatmap")
RAM_HEATMAP = LakeTable("gold", "ram_heatmap")
MINING_SUMMARY = LakeTable("gold", "mining_summary")
BOARD_HISTORY = LakeTable("gold", "board_history")
HUMANS_VS_AI = LakeTable("gold", "humans_vs_ai")
SPLIT_COMPARISON = LakeTable("gold", "split_comparison")
VERIFICATION_STATS = LakeTable("gold", "verification_stats")
GAME_PLAYS = LakeTable("gold", "game_plays")
ITCH_PLAYS = LakeTable("gold", "itch_plays")
HUMAN_DROPOFF = LakeTable("gold", "human_dropoff")
CONTENT_RANKING = LakeTable("gold", "content_ranking")
VARIANT_SCORES = LakeTable("gold", "variant_scores")
ENGAGEMENT_EXPERIMENTS = LakeTable("gold", "engagement_experiments")
EXPERIMENT_PLAN = LakeTable("gold", "experiment_plan")
SEARCH_TURNS = LakeTable("gold", "search_turns")
SEARCH_WORKER_KINDS = LakeTable("gold", "search_worker_kinds")
TRAINING_ROUNDS = LakeTable("gold", "training_rounds")
PROMOTION_ROI = LakeTable("gold", "promotion_roi")
LAB_RUN_TRACES = LakeTable("gold", "lab_run_traces")
LAB_TRACE_DAILY = LakeTable("gold", "lab_trace_daily")
LINEAGE_NODES = LakeTable("gold", "lineage_nodes")
LINEAGE_EDGES = LakeTable("gold", "lineage_edges")

live_rows: TTLCache[LakeTable, list[Row]] = TTLCache(maxsize=TABLES, ttl=LIVE_SECONDS)
served_rows: TTLCache[LakeTable, list[Row]] = TTLCache(maxsize=TABLES, ttl=SERVED_SECONDS)
# The last rows of every served table, so a lake outage shows a slightly old board instead of none.
kept_rows: dict[LakeTable, list[Row]] = {}
# TTLCache is not thread-safe and FastAPI runs sync endpoints in a thread pool.
caching = Lock()


def opened(table: LakeTable) -> DeltaTable | None:
    try:
        return DeltaTable(table.uri, storage_options=LAKE_STORAGE)
    except TableNotFoundError:
        return None


@contextmanager
def reading(table: LakeTable) -> Iterator[None]:
    try:
        yield
    except (DeltaError, OSError) as error:
        raise LakeUnavailable(f"The lake cannot read {table.full_name}: {error}") from error


def loaded(table: LakeTable) -> list[Row]:
    with reading(table):
        delta = opened(table)
        return [] if delta is None else delta.to_pyarrow_table().to_pylist()


def rows(table: LakeTable) -> list[Row]:
    cache = live_rows if table.layer == "live" else served_rows
    with caching:
        found = cache.get(table)
    if found is not None:
        return found
    try:
        found = loaded(table)
    except LakeUnavailable as error:
        with caching:
            kept = kept_rows.get(table)
            if kept is None:
                raise
            # The kept rows stand in for the next reads too, so one failed read waits on the lake, not every request.
            cache[table] = kept
        logger.warning(f"{error}; serving its last rows")
        return kept
    with caching:
        cache[table] = found
        if cache is served_rows:
            kept_rows[table] = found
    return found


def of_game(table: LakeTable, game: str) -> list[Row]:
    return [row for row in rows(table) if row["game"] == game]


def models[T: BaseModel](model: type[T], found: list[Row]) -> list[T]:
    fields = model.model_fields
    return [model(**{name: row[name] for name in fields}) for row in found]


def rows_as_of(table: LakeTable, moment: datetime) -> list[Row] | None:
    with reading(table):
        delta = opened(table)
        if delta is None or moment < earliest(delta):
            return None
        delta.load_as_version(moment)
        return delta.to_pyarrow_table().to_pylist()


def earliest(delta: DeltaTable) -> datetime:
    oldest = delta.history()[-1]
    return datetime.fromtimestamp(oldest["timestamp"] / MILLISECONDS, tz=UTC)


def a_day_before(moment: datetime) -> datetime:
    return moment - timedelta(days=1)
