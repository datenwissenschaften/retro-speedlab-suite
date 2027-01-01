from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.streaming.query import StreamingQuery

from retrospeedlab import topics
from retrospeedlab.lake.batch.maintenance import compact_small_files
from retrospeedlab.lake.lake.catalog import (
    ARTICLE_METRICS,
    DONATIONS,
    EVENTS,
    GAME_RUNS,
    GPU_METRICS,
    HIGHSCORES,
    HOST_METRICS,
    HOST_STATUS,
    LAB_RUNS,
    LEVEL_RUNS,
    LIVE_RUN,
    REPORTS,
    RUN_VERSIONS,
    Table,
)
from retrospeedlab.lake.lake.tables import ensure
from retrospeedlab.lake.lake.write import merge_newer
from retrospeedlab.lake.quality.gate import Gate, QualityFailure, ensure_stream_failures, stream_gate
from retrospeedlab.lake.settings import Settings
from retrospeedlab.lake.stream import rows, search_rows
from retrospeedlab.lake.stream.search import search_batch
from retrospeedlab.lake.stream.status import StreamStatus

LIVE_QUERY = "live"
ENTITIES_QUERY = "entities"
SEARCH_QUERY = "search"
BRONZE_APP = "retro-speedlab-lakehouse-bronze"
SCHEDULER_POOL = "spark.scheduler.pool"


def pooled(pool: str, events: DataFrame) -> DataFrame:
    events.sparkSession.sparkContext.setLocalProperty(SCHEDULER_POOL, pool)
    return events


def kafka_rows(spark: SparkSession, settings: Settings, topics: tuple[str, ...]) -> DataFrame:
    return (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", settings.kafka.bootstrap)
        .option("subscribe", ",".join(topics))
        .option("startingOffsets", "earliest")
        .option("failOnDataLoss", "true")
        .load()
    )


def kafka_events(spark: SparkSession, settings: Settings, topics: tuple[str, ...]) -> DataFrame:
    return rows.parsed(kafka_rows(spark, settings, topics))


def write_if_any(table: Table, settings: Settings, gate: Gate, batch: DataFrame) -> None:
    if batch.isEmpty():
        return
    merge_newer(table, settings.lake, batch, gate)
    compact_small_files(batch.sparkSession, table, settings.lake)


def live_batch(settings: Settings, status: StreamStatus, events: DataFrame) -> None:
    if events.isEmpty():
        return
    run = rows.live_run(events)
    write_if_any(LIVE_RUN, settings, status.gate, run)
    status.observe(events)


def bronze_append(settings: Settings, events: DataFrame, batch_id: int) -> None:
    bronze = rows.bronze_events(events)
    ensure(EVENTS, settings.lake, bronze)
    (
        bronze.write.format("delta")
        .mode("append")
        .option("txnAppId", BRONZE_APP)
        .option("txnVersion", str(batch_id))
        .save(EVENTS.location(settings.lake))
    )


def entities_batch(settings: Settings, gate: Gate, events: DataFrame, batch_id: int) -> None:
    if events.isEmpty():
        return
    events.persist()
    bronze_append(settings, events, batch_id)
    try:
        for table, transform in SERVED[1:]:
            write_if_any(table, settings, gate, transform(events))
    except QualityFailure:
        gate.flush(events.sparkSession, settings.lake)
        raise
    gate.flush(events.sparkSession, settings.lake)
    events.unpersist()


SERVED = (
    (LIVE_RUN, rows.live_run),
    (RUN_VERSIONS, rows.run_versions),
    (GAME_RUNS, rows.game_runs),
    (REPORTS, rows.reports),
    (LAB_RUNS, rows.lab_runs),
    (HIGHSCORES, rows.highscores),
    (LEVEL_RUNS, rows.level_runs),
    (DONATIONS, rows.donations),
    (ARTICLE_METRICS, rows.article_metrics),
    (HOST_STATUS, rows.host_status),
    (HOST_METRICS, rows.host_history),
    (GPU_METRICS, rows.gpu_history),
)


def ensure_served(spark: SparkSession, settings: Settings) -> None:
    nothing = rows.parsed(spark.createDataFrame([], rows.KAFKA_ROW))
    for table, transform in SERVED:
        ensure(table, settings.lake, transform(nothing))
    ensure_stream_failures(spark, settings.lake)


def start(spark: SparkSession, settings: Settings) -> list[StreamingQuery]:
    ensure_served(spark, settings)
    status = StreamStatus(settings, stream_gate(LIVE_QUERY))
    entities_gate = stream_gate(ENTITIES_QUERY)
    live = (
        kafka_events(spark, settings, (rows.LIVE_TOPIC,))
        .writeStream.queryName(LIVE_QUERY)
        .option("checkpointLocation", str(settings.lake.checkpoints / LIVE_QUERY))
        .trigger(processingTime=f"{settings.stream.live_trigger_seconds} seconds")
        .foreachBatch(lambda events, _: live_batch(settings, status, pooled(LIVE_QUERY, events)))
        .start()
    )
    entities = (
        kafka_events(spark, settings, topics.BACKEND_TOPICS)
        .writeStream.queryName(ENTITIES_QUERY)
        .option("checkpointLocation", str(settings.lake.checkpoints / ENTITIES_QUERY))
        .trigger(processingTime=f"{settings.stream.silver_trigger_seconds} seconds")
        .foreachBatch(
            lambda events, batch_id: entities_batch(settings, entities_gate, pooled(ENTITIES_QUERY, events), batch_id)
        )
        .start()
    )
    search_gate = stream_gate(SEARCH_QUERY)
    search = (
        search_rows.parsed(kafka_rows(spark, settings, topics.SEARCH_TOPICS))
        .writeStream.queryName(SEARCH_QUERY)
        .option("checkpointLocation", str(settings.lake.checkpoints / SEARCH_QUERY))
        .trigger(processingTime=f"{settings.stream.search_trigger_seconds} seconds")
        .foreachBatch(
            lambda events, batch_id: search_batch(settings, search_gate, pooled(SEARCH_QUERY, events), batch_id)
        )
        .start()
    )
    return [live, entities, search]
