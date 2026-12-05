import threading
from datetime import UTC, datetime, timedelta

from delta.tables import DeltaTable
from loguru import logger
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType, TimestampType

from retrospeedlab.lake.lake.catalog import (
    PLATFORM_JOBS,
    PLATFORM_MAINTENANCE,
    PLATFORM_TABLES,
    QUALITY_REPORTS,
    RAW_DAYS,
    RETENTION_HOURS,
    STREAM_OWNED,
    STREAM_QUALITY_REPORTS,
    Layer,
    Table,
)
from retrospeedlab.lake.lake.tables import exists, read
from retrospeedlab.lake.lake.write import merge
from retrospeedlab.lake.quality.gate import Gate
from retrospeedlab.lake.settings import LakeSettings

JOB_HISTORY_DAYS = 30
BUDGET = timedelta(minutes=30)
CANCEL_EVERY_SECONDS = 5.0
HISTORY_COLUMNS = {PLATFORM_JOBS: "started_at", QUALITY_REPORTS: "checked_at", STREAM_QUALITY_REPORTS: "checked_at"}
FRAGMENTED_AT = 50
SMALL_FILE_BYTES = 8 * 1024 * 1024
OPTIMIZE_MIN_FILE_SIZE = "spark.databricks.delta.optimize.minFileSize"
MAINTAINED = StructType(
    [StructField("table", StringType(), False), StructField("maintained_at", TimestampType(), False)]
)


def compact(spark: SparkSession, table: Table, lake: LakeSettings) -> None:
    optimizer = DeltaTable.forPath(spark, table.location(lake)).optimize()
    if table.zorder:
        optimizer.executeZOrderBy(*table.zorder)
        return
    optimizer.executeCompaction()


def compact_small_files(spark: SparkSession, table: Table, lake: LakeSettings) -> None:
    if not exists(spark, table, lake) or files(spark, table, lake) < FRAGMENTED_AT:
        return
    spark.conf.set(OPTIMIZE_MIN_FILE_SIZE, str(SMALL_FILE_BYTES))
    try:
        compact(spark, table, lake)
    finally:
        spark.conf.unset(OPTIMIZE_MIN_FILE_SIZE)
    logger.info(f"Compacted the small files of {table.full_name}")


def vacuum(spark: SparkSession, table: Table, lake: LakeSettings) -> None:
    DeltaTable.forPath(spark, table.location(lake)).vacuum(float(RETENTION_HOURS[table.retention]))


def expire(spark: SparkSession, table: Table, lake: LakeSettings, now: datetime) -> None:
    if table.layer is Layer.BRONZE and "date" in table.partitions:
        cutoff = (now - timedelta(days=RAW_DAYS)).date()
        DeltaTable.forPath(spark, table.location(lake)).delete(F.col("date") < F.lit(cutoff))
    if table in HISTORY_COLUMNS:
        cutoff_at = now - timedelta(days=JOB_HISTORY_DAYS)
        column = HISTORY_COLUMNS[table]
        DeltaTable.forPath(spark, table.location(lake)).delete(F.col(column) < F.lit(cutoff_at))


def files(spark: SparkSession, table: Table, lake: LakeSettings) -> int:
    detail = DeltaTable.forPath(spark, table.location(lake)).detail().first()
    if detail is None:
        raise ValueError(f"{table.full_name} has no detail")
    return int(detail["numFiles"])


def least_recently_maintained_first(spark: SparkSession, tables: tuple[Table, ...], lake: LakeSettings) -> list[Table]:
    named = {table.full_name: table for table in tables}
    measured = read(spark, PLATFORM_TABLES, lake).select("table", "files")
    if exists(spark, PLATFORM_MAINTENANCE, lake):
        measured = measured.join(read(spark, PLATFORM_MAINTENANCE, lake), "table", "left")
    else:
        measured = measured.withColumn("maintained_at", F.lit(None).cast(TimestampType()))
    order = (F.col("maintained_at").asc_nulls_first(), F.col("files"), F.col("table"))
    return [named[row["table"]] for row in measured.orderBy(*order).collect() if row["table"] in named]


def record_maintained(spark: SparkSession, lake: LakeSettings, gate: Gate, tables: list[Table], now: datetime) -> None:
    if not tables:
        return
    maintained = spark.createDataFrame([(table.full_name, now) for table in tables], MAINTAINED)
    merge(PLATFORM_MAINTENANCE, lake, maintained, gate)


def maintain_table(spark: SparkSession, table: Table, lake: LakeSettings, now: datetime) -> None:
    expire(spark, table, lake, now)
    if table not in STREAM_OWNED:
        compact(spark, table, lake)
    vacuum(spark, table, lake)
    logger.info(f"Maintained {table.full_name}")


def cancel_until(spark: SparkSession, done: threading.Event) -> None:
    while not done.is_set():
        spark.sparkContext.cancelAllJobs()
        done.wait(CANCEL_EVERY_SECONDS)


def maintain(
    spark: SparkSession, tables: tuple[Table, ...], lake: LakeSettings, gate: Gate, now: datetime, budget: timedelta
) -> int:
    deadline = datetime.now(UTC) + budget
    done = threading.Event()
    stop = threading.Timer(budget.total_seconds(), cancel_until, (spark, done))
    stop.start()
    maintained: list[Table] = []
    try:
        for table in least_recently_maintained_first(spark, tables, lake):
            if datetime.now(UTC) >= deadline:
                break
            maintain_table(spark, table, lake, now)
            maintained.append(table)
    except Exception:
        if datetime.now(UTC) < deadline:
            raise
    finally:
        done.set()
        stop.cancel()
        stop.join()
        record_maintained(spark, lake, gate, maintained, now)
    if datetime.now(UTC) >= deadline:
        logger.warning(f"Maintenance took {budget}; it maintained {len(maintained)} tables, the next night goes on")
    return len(maintained)
