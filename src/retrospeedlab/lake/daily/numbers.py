from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import LongType, StringType, StructField, StructType

from retrospeedlab import daily_numbers as daily
from retrospeedlab.experiments import EXPERIMENTS
from retrospeedlab.lake.batch.gold import DEPLOYED
from retrospeedlab.lake.engagement.events import umami_cells
from retrospeedlab.lake.engagement.findings import VARIANT_GOAL, VARIANT_VIEW
from retrospeedlab.lake.engagement.stream import TWITCH_MINUTES
from retrospeedlab.lake.engagement.umami import CELLS, UMAMI
from retrospeedlab.lake.sources.bronze import newest_records, stream_of
from retrospeedlab.lake.sources.plays import ALL_TIME
from retrospeedlab.lake.sources.registry import DAILY, NUMBERS, PLAYS
from retrospeedlab.lake.sources.silver import MODE_PLAYS, NUMBER
from retrospeedlab.lake.stream.search_rows import CHAT_EVENTS, field
from retrospeedlab.uptime import PERCENT

CTA = "cta_copy"
ERROR_EVENTS = "events"
UPTIME = "uptime/"
MINUTES_PER_DAY = 24 * 60
SITE_DAY = StructType(
    [
        StructField("date", StringType(), False),
        StructField("visitors", LongType(), False),
    ]
)


def named(rows: DataFrame, metric: str, value: Column) -> DataFrame:
    return rows.select("date", F.lit(metric).alias("metric"), value.cast("double").alias("value"))


def last_of_day(rows: DataFrame, value: str, at: str) -> DataFrame:
    return rows.groupBy(F.to_date(at).alias("date")).agg(F.max_by(value, at).alias("level"))


# a counter's day is its last count less the day before's; without the day before it stays missing
def increases(levels: DataFrame, metric: str) -> DataFrame:
    before = levels.select(F.date_add("date", 1).alias("date"), F.col("level").alias("before"))
    return named(levels.join(before, "date"), metric, F.col("level") - F.col("before"))


def twitch_numbers(searched: DataFrame) -> list[DataFrame]:
    minutes = searched.where(F.col("topic") == TWITCH_MINUTES).select(
        F.to_timestamp(field("minute")).alias("minute"),
        field("live").cast("boolean").alias("live"),
        field("viewers").cast("double").alias("viewers"),
        field("followers").cast("double").alias("followers"),
    )
    live = minutes.where("live").groupBy(F.to_date("minute").alias("date")).agg(F.avg("viewers").alias("viewers"))
    return [
        named(live, daily.TWITCH_VIEWERS, F.col("viewers")),
        increases(last_of_day(minutes, "followers", "minute"), daily.TWITCH_FOLLOWERS),
    ]


def chat_messages(searched: DataFrame) -> DataFrame:
    chat = searched.where(F.col("topic") == CHAT_EVENTS).select(
        F.to_date(F.to_timestamp(field("minute"))).alias("date"), field("messages").cast("long").alias("messages")
    )
    return named(chat.groupBy("date").agg(F.sum("messages").alias("messages")), daily.CHAT_MESSAGES, F.col("messages"))


def source_numbers(records: DataFrame, source: str) -> DataFrame:
    numbers = stream_of(records, source, NUMBERS).select(F.from_json("body", NUMBER).alias("number"), "fetched_at")
    return numbers.select("number.metric", "number.value", "fetched_at")


def error_events(records: DataFrame) -> DataFrame:
    events = source_numbers(records, "bugsink").where(F.col("metric") == ERROR_EVENTS)
    return increases(last_of_day(events, "value", "fetched_at"), daily.ERRORS)


def downtime(records: DataFrame) -> DataFrame:
    uptimes = source_numbers(records, "uptime").where(F.col("metric").startswith(UPTIME))
    last = uptimes.groupBy(F.to_date("fetched_at").alias("date"), "metric").agg(
        F.max_by("value", "fetched_at").alias("uptime")
    )
    worst = last.groupBy("date").agg(F.min("uptime").alias("uptime"))
    return named(worst, daily.DOWNTIME, (F.lit(PERCENT) - F.col("uptime")) / PERCENT * MINUTES_PER_DAY)


def plays(records: DataFrame, source: str, metric: str) -> DataFrame:
    modes = stream_of(records, source, PLAYS).select(F.from_json("body", MODE_PLAYS).alias("plays"), "fetched_at")
    started = F.aggregate(F.map_values("plays.started"), F.lit(0).cast("long"), lambda total, count: total + count)
    fetched = modes.where(F.col("plays.window") == ALL_TIME).groupBy("fetched_at").agg(F.sum(started).alias("started"))
    return increases(last_of_day(fetched, "started", "fetched_at"), metric)


def visitors(records: DataFrame) -> DataFrame:
    days = newest_records(stream_of(records, UMAMI, DAILY)).select(F.from_json("body", SITE_DAY).alias("day"))
    return named(days.select(F.to_date("day.date").alias("date"), "day.visitors"), daily.VISITORS, F.col("visitors"))


def cta_click_rate(records: DataFrame) -> DataFrame:
    cta = EXPERIMENTS[CTA]
    views = [f"{CTA}|{variant}" for variant in cta.variants]
    clicks = [f"{CTA}|{variant}|{cta.goals[0]}" for variant in cta.variants]
    cells = umami_cells(newest_records(stream_of(records, UMAMI, CELLS)))
    counted = cells.groupBy(F.to_date("hour").alias("date")).agg(
        F.sum(F.when((F.col("event") == VARIANT_VIEW) & F.col("cell").isin(*views), F.col("total"))).alias("views"),
        F.sum(F.when((F.col("event") == VARIANT_GOAL) & F.col("cell").isin(*clicks), F.col("total"))).alias("clicks"),
    )
    rate = F.coalesce(F.col("clicks"), F.lit(0)) * PERCENT / F.col("views")
    return named(counted.where(F.col("views") > 0), daily.CTA_CLICK_RATE, rate)


# a day the search reported on without a new record broke none
def records_broken(records_daily: DataFrame, versions: DataFrame) -> DataFrame:
    reported = versions.select(F.to_date("received_at").alias("date")).distinct()
    broken = records_daily.where(F.col("saved_seconds") > 0).groupBy("date").agg(F.count("*").alias("records"))
    return named(reported.join(broken, "date", "left"), daily.RECORDS, F.coalesce(F.col("records"), F.lit(0)))


# Tempo's daily lab costs hold every day it watched the lab, so a day there without a deployed run deployed none
def lab_numbers(lab_runs: DataFrame, trace_daily: DataFrame) -> list[DataFrame]:
    deployed = (
        lab_runs.where(F.col("outcome") == DEPLOYED)
        .groupBy(F.to_date("started_at").alias("date"))
        .agg(F.count("*").alias("deployed"))
    )
    watched = trace_daily.join(deployed, "date", "left")
    return [
        named(watched, daily.LAB_DEPLOYED, F.coalesce(F.col("deployed"), F.lit(0))),
        named(trace_daily, daily.LAB_SPEND, F.col("cost_usd")),
    ]
