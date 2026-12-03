from datetime import datetime, timedelta
from functools import reduce

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from retrospeedlab import daily_numbers as daily
from retrospeedlab.lake.batch.lab_runs import served_lab_runs
from retrospeedlab.lake.daily.catalog import DAILY_NUMBERS
from retrospeedlab.lake.daily.numbers import (
    chat_messages,
    cta_click_rate,
    downtime,
    error_events,
    lab_numbers,
    plays,
    records_broken,
    twitch_numbers,
    visitors,
)
from retrospeedlab.lake.lake.catalog import RECORDS_DAILY, RUN_VERSIONS, SEARCH_EVENTS, SOURCES
from retrospeedlab.lake.lake.tables import read
from retrospeedlab.lake.lake.write import replace_counted
from retrospeedlab.lake.quality.gate import Gate
from retrospeedlab.lake.settings import LakeSettings
from retrospeedlab.lake.sources.catalog import TRACE_DAILY

# yesterday and the seven days before it, which the backend compares
DAYS = 8
DAY = timedelta(days=1)


def build_daily_numbers(spark: SparkSession, lake: LakeSettings, gate: Gate, now: datetime) -> int:
    today = now.date()
    first = today - DAYS * DAY
    # a counter's first day needs the day before it
    since = F.col("date") >= F.lit(first - DAY)
    searched = read(spark, SEARCH_EVENTS, lake).where(since)
    records = read(spark, SOURCES, lake).where(since)
    versions = read(spark, RUN_VERSIONS, lake).where(F.to_date("received_at") >= F.lit(first - DAY))
    found = [
        *twitch_numbers(searched),
        chat_messages(searched),
        plays(records, "umami", daily.GAMES_PLAYS),
        plays(records, "itch", daily.ITCH_PLAYS),
        visitors(records),
        cta_click_rate(records),
        records_broken(read(spark, RECORDS_DAILY, lake).where(since), versions),
        *lab_numbers(served_lab_runs(spark, lake), read(spark, TRACE_DAILY, lake).where(since)),
        error_events(records),
        downtime(records),
    ]
    numbers = reduce(DataFrame.unionByName, found).where(
        F.col("date").between(F.lit(first), F.lit(today - DAY)) & F.col("value").isNotNull()
    )
    return replace_counted(DAILY_NUMBERS, lake, numbers.withColumn("computed_at", F.lit(now)), gate)
