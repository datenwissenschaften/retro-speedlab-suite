from datetime import UTC, datetime, timedelta

from experimentation_toolkit import PrimaryMetric
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import BooleanType, DoubleType, LongType, StringType, StructField, StructType, TimestampType

from retrospeedlab.lake.engagement.analysis import Judged, balanced, judged_all
from retrospeedlab.lake.engagement.catalog import (
    COMMUNITY_DAILY,
    CONTENT_RANKING,
    ENGAGEMENT_EVENTS,
    ENGAGEMENT_EXPERIMENTS,
    EXPERIMENT_PLAN,
    TWITCH_CHANNEL_OUTCOMES,
)
from retrospeedlab.lake.engagement.channel import channel_outcomes
from retrospeedlab.lake.engagement.discord import ACTIVITY, DISCORD, DiscordActivity
from retrospeedlab.lake.engagement.events import engagement_events
from retrospeedlab.lake.engagement.findings import holdout_findings, site_findings, stream_findings
from retrospeedlab.lake.engagement.plan import PLAN, choices, plan_rows, settled, with_primaries
from retrospeedlab.lake.engagement.ranking import RANKING, ranking_rows, surface_totals
from retrospeedlab.lake.engagement.shipped import shipped_winners
from retrospeedlab.lake.engagement.stream import chat_minutes, exposure_rows, twitch_minutes
from retrospeedlab.lake.engagement.umami import CELLS, UMAMI, UmamiCells
from retrospeedlab.lake.lake.catalog import EVENTS, GAMES, SEARCH_EVENTS
from retrospeedlab.lake.lake.tables import exists, read
from retrospeedlab.lake.lake.write import replace, replace_counted
from retrospeedlab.lake.quality.gate import Gate
from retrospeedlab.lake.settings import Settings
from retrospeedlab.lake.sources.bronze import ingest, latest
from retrospeedlab.lake.sources.catalog import BLUESKY_POSTS
from retrospeedlab.lake.sources.record import Source
from retrospeedlab.lake.sources.umami import GAMES_WEBSITE

WWW = "www"
GAMES_SITE = "games"
NO_POSTS = "post string, engagement_24h long, followers_24h long"
RESULT = StructType(
    [
        StructField("experiment", StringType(), False),
        StructField("kind", StringType(), False),
        StructField("metric", StringType(), False),
        StructField("primary", BooleanType(), False),
        StructField("control", StringType(), False),
        StructField("treatment", StringType(), False),
        StructField("control_n", LongType(), False),
        StructField("treatment_n", LongType(), False),
        StructField("enough", BooleanType(), False),
        StructField("control_estimate", DoubleType(), True),
        StructField("treatment_estimate", DoubleType(), True),
        StructField("effect", DoubleType(), True),
        StructField("ci_lower", DoubleType(), True),
        StructField("ci_upper", DoubleType(), True),
        StructField("confidence", DoubleType(), True),
        StructField("p_value", DoubleType(), True),
        StructField("holm_p", DoubleType(), True),
        StructField("bh_p", DoubleType(), True),
        StructField("srm_p", DoubleType(), True),
        StructField("srm_ok", BooleanType(), False),
        StructField("verdict", StringType(), False),
        StructField("winner", StringType(), True),
        StructField("computed_at", TimestampType(), False),
    ]
)


def umami_cells(settings: Settings) -> UmamiCells:
    websites = {WWW: settings.sources.umami.website, GAMES_SITE: GAMES_WEBSITE}
    return UmamiCells(settings.sources.umami, websites, settings.engagement.backfill_hours)


def engagement_sources(settings: Settings) -> list[Source]:
    return [umami_cells(settings), DiscordActivity(settings.sources.discord)]


def build_engagement(spark: SparkSession, settings: Settings, gate: Gate, now: datetime) -> int:
    engagement = settings.engagement
    ingest(spark, settings.lake, gate, umami_cells(settings))
    records = latest(spark, settings.lake, UMAMI, CELLS)
    searched = read(spark, SEARCH_EVENTS, settings.lake)
    chat = chat_minutes(searched)
    backend = read(spark, EVENTS, settings.lake)
    outcomes = channel_outcomes(exposure_rows(backend), twitch_minutes(searched), chat)
    replace(TWITCH_CHANNEL_OUTCOMES, settings.lake, outcomes, gate)
    channel = read(spark, TWITCH_CHANNEL_OUTCOMES, settings.lake)
    found = exists(spark, BLUESKY_POSTS, settings.lake)
    posts = read(spark, BLUESKY_POSTS, settings.lake) if found else spark.createDataFrame([], NO_POSTS)
    events = engagement_events(records, backend, chat, channel, posts, now, engagement.window_days)
    replace(ENGAGEMENT_EVENTS, settings.lake, events, gate)
    catalog = [row["slug"] for row in read(spark, GAMES, settings.lake).select("slug").collect()]
    totals = surface_totals(read(spark, ENGAGEMENT_EVENTS, settings.lake), catalog, engagement)
    rows = ranking_rows(totals, engagement, now)
    replace(CONTENT_RANKING, settings.lake, spark.createDataFrame(rows, RANKING), gate)
    return len(rows)


def result_row(judged: Judged, now: datetime) -> tuple[object, ...]:
    finding, result = judged.finding, judged.finding.result
    arms = finding.arms
    head = (arms.experiment, arms.kind, finding.metric, finding.primary, arms.control, arms.treatment)
    sizes = (finding.control_n, finding.treatment_n, result is not None)
    srm_p = None if judged.srm is None else judged.srm.p_value
    tail = (judged.holm_p, judged.bh_p, srm_p, balanced(judged.srm), judged.verdict, judged.winner, now)
    if result is None:
        return (*head, *sizes, None, None, None, None, None, None, None, *tail)
    interval = result.confidence_interval
    estimates = (
        result.control_estimate,
        result.treatment_estimate,
        result.absolute_effect,
        interval.lower,
        interval.upper,
        interval.confidence_level,
        result.p_value,
    )
    return (*head, *sizes, *estimates, *tail)


def previous_choices(spark: SparkSession, settings: Settings) -> dict[str, PrimaryMetric]:
    if not exists(spark, EXPERIMENT_PLAN, settings.lake):
        return {}
    planned = read(spark, EXPERIMENT_PLAN, settings.lake).select("experiment", "metric", "metric_since").collect()
    return {
        row["experiment"]: PrimaryMetric(metric=row["metric"], since=row["metric_since"].replace(tzinfo=UTC))
        for row in planned
    }


def build_engagement_experiments(spark: SparkSession, settings: Settings, gate: Gate, now: datetime) -> int:
    engagement = settings.engagement
    since = now - timedelta(days=engagement.window_days)
    searched = read(spark, SEARCH_EVENTS, settings.lake).where(F.col("event_at") >= F.lit(since))
    exposures = exposure_rows(read(spark, EVENTS, settings.lake).where(F.col("event_at") >= F.lit(since)))
    records = latest(spark, settings.lake, UMAMI, CELLS).where(F.col("fetched_at") >= F.lit(since))
    findings = [
        *holdout_findings(read(spark, ENGAGEMENT_EVENTS, settings.lake), engagement),
        *site_findings(records, engagement),
        *stream_findings(exposures, twitch_minutes(searched), chat_minutes(searched), engagement),
    ]
    chosen = choices(findings, previous_choices(spark, settings), engagement, now)
    shipped = shipped_winners()
    judged = settled(judged_all(with_primaries(findings, chosen)), chosen, shipped, engagement, now)
    rows = [result_row(item, now) for item in judged]
    replace(ENGAGEMENT_EXPERIMENTS, settings.lake, spark.createDataFrame(rows, RESULT), gate)
    planned = plan_rows(judged, chosen, shipped, engagement, now)
    replace(EXPERIMENT_PLAN, settings.lake, spark.createDataFrame(planned, PLAN), gate)
    return len(rows) + len(planned)


def build_community(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    ingest(spark, settings.lake, gate, DiscordActivity(settings.sources.discord))
    days = latest(spark, settings.lake, DISCORD, ACTIVITY).select(
        F.to_date(F.get_json_object("body", "$.date")).alias("date"),
        F.get_json_object("body", "$.messages").cast("long").alias("discord_messages"),
        F.get_json_object("body", "$.joins").cast("long").alias("discord_joins"),
        F.col("fetched_at").alias("measured_at"),
    )
    return replace_counted(COMMUNITY_DAILY, settings.lake, days, gate)
