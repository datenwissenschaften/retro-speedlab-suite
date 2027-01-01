import json
import time
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from py4j.protocol import Py4JJavaError
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from retrospeedlab.lake.batch import maintenance
from retrospeedlab.lake.batch.api import SNAPSHOT
from retrospeedlab.lake.batch.gold import build_gold
from retrospeedlab.lake.batch.maintenance import (
    BUDGET,
    compact_small_files,
    files,
    least_recently_maintained_first,
    maintain,
)
from retrospeedlab.lake.batch.platform import JobRun, build_platform, record_job
from retrospeedlab.lake.batch.silver import build_silver
from retrospeedlab.lake.lake.catalog import (
    API,
    ARTICLE_METRICS,
    CORE_TABLES,
    DONATIONS,
    EVENTS,
    GAME_RUNS,
    GAME_SUMMARY,
    GAMES,
    HIGHSCORES,
    LAB_PROGRESS,
    LAB_RUNS,
    LEVEL_COSTS,
    LEVEL_RUNS,
    LIVE_RUN,
    PLATFORM_JOBS,
    PLATFORM_TABLES,
    QUALITY_FAILURES,
    QUALITY_REPORTS,
    RECORDS_DAILY,
    REPORTS,
    RUN_VERSIONS,
    STREAM_OWNED,
    STREAM_QUALITY_FAILURES,
    STREAM_QUALITY_REPORTS,
    STREAM_STATUS,
    SUPPORTER_COUNTS,
    Table,
)
from retrospeedlab.lake.lake.tables import exists, read
from retrospeedlab.lake.lake.write import append
from retrospeedlab.lake.quality.gate import QualityFailure, batch_gate, stream_gate
from retrospeedlab.lake.settings import LakeSettings, Settings
from retrospeedlab.lake.stream import rows
from retrospeedlab.lake.stream.job import SERVED, ensure_served, entities_batch, live_batch
from retrospeedlab.lake.stream.search import PULSES
from retrospeedlab.lake.stream.status import StreamStatus
from tests.lake.conftest import event, fixture, kafka_rows

START = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)


def run(seconds: float, won: bool) -> dict[str, Any]:
    speedrun = fixture("speedrun.json")
    return {**speedrun, "seconds": seconds, "won": won, "updated_at": START.isoformat()}


def old_major_run(seconds: float) -> dict[str, Any]:
    speedrun = run(seconds, True)
    return {**speedrun, "game": {**speedrun["game"], "version": "0.9.0"}}


def events() -> list[dict[str, Any]]:
    lab_run = fixture("lab-runs.json")[0]
    report = {
        "id": 107,
        "game": "comet_courier",
        "name": "2026-11-14T2007.md",
        "headline": "Lab run saves 27.7 seconds",
        "lines": ["One", "Two"],
        "created": START.isoformat(),
        "updated": START.isoformat(),
    }
    highscore = {
        "id": 7,
        "game": "comet_courier",
        "version": "1.0",
        "name": "Ada",
        "frames": 9000,
        "set_at": "2026-11-15T12:00:00Z",
    }
    return [
        event(1, "runs.snapshots", "comet_courier", run(150.0, True), START),
        event(2, "runs.live", "comet_courier", run(144.6, True), START + timedelta(seconds=3)),
        event(
            3, "lab.runs", "comet_courier/2026-11-14T2007", {k: v for k, v in lab_run.items() if k != "progress"}, START
        ),
        event(4, "lab.reports", "comet_courier/2026-11-14T2007.md", report, START),
        event(5, "highscores.entries", "7", highscore, START),
        event(6, "runs.live", "comet_courier", run(144.0, True), START + timedelta(seconds=6)),
    ]


def api_snapshots(spark: SparkSession, settings: Settings) -> None:
    taken = [
        ("/games", None, 200, json.dumps(fixture("games.json")), START),
        ("/games/{slug}/lab-runs", "comet_courier", 200, json.dumps(fixture("lab-runs.json")), START),
    ]
    snapshots = spark.createDataFrame(taken, SNAPSHOT).withColumn("date", F.to_date("fetched_at"))
    append(API, settings.lake, snapshots, batch_gate("test"))


def stream_events(spark: SparkSession, settings: Settings, streamed: list[dict[str, Any]]) -> None:
    ensure_served(spark, settings)
    parsed = rows.parsed(kafka_rows(spark, streamed))
    entities_batch(settings, stream_gate("entities"), parsed, 0)
    entities_batch(settings, stream_gate("entities"), parsed, 0)
    live_batch(settings, StreamStatus(settings, stream_gate("live")), parsed.where("topic = 'runs.live'"))


def test_stream_serves_the_newest_live_run_and_keeps_every_event(spark: SparkSession, settings: Settings) -> None:
    stream_events(spark, settings, events())
    live = read(spark, LIVE_RUN, settings.lake).collect()
    assert [(row["slot"], row["game"], row["event_id"]) for row in live] == [("live", "comet_courier", 6)]
    assert json.loads(live[0]["payload"])["seconds"] == 144.0
    assert read(spark, EVENTS, settings.lake).count() == 6
    assert read(spark, RUN_VERSIONS, settings.lake).count() == 3
    assert read(spark, GAME_RUNS, settings.lake).select("event_id", "seconds").collect()[0].asDict() == {
        "event_id": 6,
        "seconds": 144.0,
    }
    assert read(spark, REPORTS, settings.lake).first()["lines"] == ["One", "Two"]  # type: ignore[index]
    assert read(spark, LAB_RUNS, settings.lake).first()["outcome"] == "deployed"  # type: ignore[index]
    assert read(spark, HIGHSCORES, settings.lake).first()["frames"] == 9000  # type: ignore[index]
    status = read(spark, STREAM_STATUS, settings.lake).first()
    assert status is not None and status["events_per_minute"] == 2


def test_stream_serves_the_newest_level_a_player_reached(spark: SparkSession, settings: Settings) -> None:
    reached = {"id": 3, "game": "comet_courier", "version": "1.0.0", "name": "Ada", "frames": 900}
    stream_events(
        spark,
        settings,
        [
            event(1, "highscores.levels", "3", {**reached, "level": 2, "set_at": "2026-11-15T12:00:00Z"}, START),
            event(2, "highscores.levels", "3", {**reached, "level": 4, "set_at": "2026-11-15T12:05:00Z"}, START),
        ],
    )

    served = read(spark, LEVEL_RUNS, settings.lake).select("id", "name", "level", "frames").collect()
    assert [row.asDict() for row in served] == [{"id": 3, "name": "Ada", "level": 4, "frames": 900}]


def test_an_older_event_never_replaces_a_newer_run(spark: SparkSession, settings: Settings) -> None:
    stream_events(spark, settings, events())
    older = rows.parsed(kafka_rows(spark, [event(2, "runs.live", "comet_courier", run(200.0, False), START)]))
    live_batch(settings, StreamStatus(settings, stream_gate("live")), older)
    assert read(spark, LIVE_RUN, settings.lake).first()["event_id"] == 6  # type: ignore[index]


def test_the_status_keeps_the_last_batch_when_the_live_run_goes_quiet(spark: SparkSession, settings: Settings) -> None:
    ensure_served(spark, settings)
    status = StreamStatus(settings, stream_gate("live"))
    for event_id, seconds in ((1, 3), (2, 6)):
        streamed = [event(event_id, "runs.live", "comet_courier", run(144.0, True), START + timedelta(seconds=seconds))]
        live_batch(settings, status, rows.parsed(kafka_rows(spark, streamed)))
    written = read(spark, STREAM_STATUS, settings.lake).first()
    assert written is not None and written["last_event_at"] == (START + timedelta(seconds=6)).replace(tzinfo=None)


def test_silver_and_gold_answer_the_questions(spark: SparkSession, settings: Settings) -> None:
    stream_events(spark, settings, events())
    api_snapshots(spark, settings)
    build_silver(spark, settings.lake, batch_gate("silver"))
    assert read(spark, GAMES, settings.lake).count() == len(fixture("games.json"))
    assert read(spark, LAB_PROGRESS, settings.lake).collect()[0]["seconds"] == -2.5
    build_gold(spark, settings.lake, batch_gate("gold"), START + timedelta(hours=1))
    summary = read(spark, GAME_SUMMARY, settings.lake).where("game = 'comet_courier'").first()
    assert summary is not None
    assert summary["record_seconds"] == 144.0
    assert summary["levels_cleared"] == 6
    assert summary["lab_runs"] == 1 and summary["lab_deployed"] == 1
    assert summary["costliest_level"] == "Stage 4"
    assert summary["saved_since_yesterday_seconds"] is None
    costliest = read(spark, LEVEL_COSTS, settings.lake).where("costliest").collect()
    assert [row["level"] for row in costliest] == ["Stage 4"]
    records = read(spark, RECORDS_DAILY, settings.lake).collect()
    assert [(row["record_seconds"], row["saved_seconds"]) for row in records] == [(144.0, 0.0)]


def test_gold_counts_supporters_and_silver_names_only_public_ones(spark: SparkSession, settings: Settings) -> None:
    tip = {
        "message_id": "m-1",
        "at": "2026-11-15T12:00:00+00:00",
        "kind": "Tip",
        "public": True,
        "name": "Jo",
        "message": "Great work!",
        "amount": 3.0,
        "currency": "EUR",
        "subscription_payment": False,
        "first_payment": False,
    }
    private = {**tip, "message_id": "m-2", "public": False, "name": None, "message": None}
    donations = [event(7, "donations.events", "m-1", tip, START), event(8, "donations.events", "m-2", private, START)]
    stream_events(spark, settings, [*events(), *donations])
    api_snapshots(spark, settings)
    build_silver(spark, settings.lake, batch_gate("silver"))
    build_gold(spark, settings.lake, batch_gate("gold"), START + timedelta(hours=1))
    assert [row["name"] for row in read(spark, DONATIONS, settings.lake).orderBy("message_id").collect()] == [
        "Jo",
        None,
    ]
    counts = read(spark, SUPPORTER_COUNTS, settings.lake).collect()
    assert [(row["kind"], row["payments"], row["public_payments"], row["amount"]) for row in counts] == [
        ("Tip", 2, 1, 6.0)
    ]


def test_silver_keeps_every_measurement_of_the_articles(spark: SparkSession, settings: Settings) -> None:
    metric = {
        "slug": "small-files-slow-uplink",
        "title": "Small files, slow uplink",
        "tags": ["spark", "deltalake"],
        "channel": "devto",
        "url": "https://dev.to/me/post",
        "published": "2026-11-30T08:00:00+00:00",
        "views": 40,
        "reactions": 3,
        "comments": 1,
        "measured": "2026-11-30T14:00:00+00:00",
    }
    later = {**metric, "views": 95, "measured": "2026-11-30T20:00:00+00:00"}
    key = "small-files-slow-uplink/devto"
    measured = [event(7, "articles.metrics", key, metric, START), event(8, "articles.metrics", key, later, START)]
    stream_events(spark, settings, [*events(), *measured])
    rows = read(spark, ARTICLE_METRICS, settings.lake).orderBy("measured").collect()
    assert [(row["views"], row["tags"]) for row in rows] == [(40, ["spark", "deltalake"]), (95, ["spark", "deltalake"])]


def test_gold_shows_only_the_current_major(spark: SparkSession, settings: Settings) -> None:
    stream_events(spark, settings, [event(0, "runs.snapshots", "comet_courier", old_major_run(90.0), START), *events()])
    api_snapshots(spark, settings)
    build_silver(spark, settings.lake, batch_gate("silver"))
    build_gold(spark, settings.lake, batch_gate("gold"), START + timedelta(hours=1))
    assert read(spark, RUN_VERSIONS, settings.lake).count() == 4
    records = read(spark, RECORDS_DAILY, settings.lake).collect()
    assert [row["record_seconds"] for row in records] == [144.0]


def test_platform_measures_tables_and_records_jobs(spark: SparkSession, settings: Settings) -> None:
    stream_events(spark, settings, events())
    gate = batch_gate("platform")
    record_job(spark, settings.lake, gate, JobRun("hourly", "run-1", "silver", START, START, "success", 3, None))
    build_platform(spark, CORE_TABLES, settings.lake, gate, START)
    tables = {row["table"]: row for row in read(spark, PLATFORM_TABLES, settings.lake).collect()}
    assert tables["bronze.events"]["rows"] == 6 and tables["bronze.events"]["store"] == "kura"
    assert tables["live.live_run"]["store"] == "lake"
    assert read(spark, PLATFORM_JOBS, settings.lake).count() == 1
    assert maintain(spark, CORE_TABLES, settings.lake, batch_gate("platform"), START, BUDGET) >= 8


def test_maintenance_ends_with_the_most_files_and_at_its_budget(spark: SparkSession, settings: Settings) -> None:
    stream_events(spark, settings, events())
    gate = batch_gate("platform")
    for run_id in ("run-1", "run-2", "run-3", "run-4", "run-5", "run-6", "run-7", "run-8", "run-9"):
        record_job(spark, settings.lake, gate, JobRun("nightly", run_id, "silver", START, START, "success", 3, None))
    build_platform(spark, CORE_TABLES, settings.lake, gate, START)
    assert least_recently_maintained_first(spark, CORE_TABLES, settings.lake)[-1] == PLATFORM_JOBS
    assert maintain(spark, CORE_TABLES, settings.lake, batch_gate("platform"), START, timedelta(0)) == 0
    assert files(spark, PLATFORM_JOBS, settings.lake) == 9
    assert maintain(spark, CORE_TABLES, settings.lake, batch_gate("platform"), START, BUDGET) >= 8
    assert files(spark, PLATFORM_JOBS, settings.lake) == 1


def test_small_files_are_compacted_once_a_table_is_fragmented(
    spark: SparkSession, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = batch_gate("platform")
    for run_id in ("run-1", "run-2", "run-3"):
        record_job(spark, settings.lake, gate, JobRun("hourly", run_id, "silver", START, START, "success", 3, None))
    monkeypatch.setattr(maintenance, "FRAGMENTED_AT", 4)
    compact_small_files(spark, PLATFORM_JOBS, settings.lake)
    assert files(spark, PLATFORM_JOBS, settings.lake) == 3
    monkeypatch.setattr(maintenance, "FRAGMENTED_AT", 3)
    compact_small_files(spark, PLATFORM_JOBS, settings.lake)
    assert files(spark, PLATFORM_JOBS, settings.lake) == 1
    assert read(spark, PLATFORM_JOBS, settings.lake).count() == 3


def test_every_table_the_stream_rewrites_is_left_to_the_stream() -> None:
    rewritten = {table for table, _ in SERVED} | {table for table, _ in PULSES} | {STREAM_STATUS}
    assert rewritten == STREAM_OWNED


def test_nightly_maintenance_leaves_the_stream_tables_uncompacted(
    spark: SparkSession, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(maintenance, "FRAGMENTED_AT", 100)
    for event_id in (1, 2, 3):
        stream_events(
            spark, settings, [event(event_id, "runs.snapshots", "comet_courier", run(150.0 - event_id, True), START)]
        )
    build_platform(spark, CORE_TABLES, settings.lake, batch_gate("platform"), START)
    fragmented = files(spark, RUN_VERSIONS, settings.lake)
    maintain(spark, CORE_TABLES, settings.lake, batch_gate("platform"), START, BUDGET)
    assert fragmented > 1 and files(spark, RUN_VERSIONS, settings.lake) == fragmented


def test_the_stream_compacts_its_own_fragmented_tables(
    spark: SparkSession, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(maintenance, "FRAGMENTED_AT", 3)
    for event_id in (1, 2, 3):
        stream_events(
            spark, settings, [event(event_id, "runs.snapshots", "comet_courier", run(150.0 - event_id, True), START)]
        )
    assert files(spark, RUN_VERSIONS, settings.lake) < 3
    assert read(spark, RUN_VERSIONS, settings.lake).count() == 3


def test_maintenance_stops_a_table_that_keeps_starting_jobs_past_its_budget(
    spark: SparkSession, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    stream_events(spark, settings, events())

    def endless(spark: SparkSession, table: Table, lake: LakeSettings) -> None:
        for _ in range(10):
            with suppress(Py4JJavaError):
                spark.range(1).foreach(lambda _: time.sleep(30))

    build_platform(spark, (EVENTS,), settings.lake, batch_gate("platform"), START)
    monkeypatch.setattr(maintenance, "compact", endless)
    started = time.monotonic()
    maintain(spark, (EVENTS,), settings.lake, batch_gate("platform"), START, timedelta(seconds=20))
    assert time.monotonic() - started < 120


def test_the_gate_blocks_a_failing_write_and_keeps_its_report(spark: SparkSession, settings: Settings) -> None:
    gate = batch_gate("test")
    duplicated = rows.parsed(
        kafka_rows(
            spark,
            [
                event(1, "runs.live", "comet_courier", run(1.0, False), START),
                event(1, "runs.live", "comet_courier", run(1.0, False), START),
            ],
        )
    )
    with pytest.raises(QualityFailure, match="silver.run_versions"):
        append(RUN_VERSIONS, settings.lake, rows.run_versions(duplicated), gate)
    gate.flush(spark, settings.lake)
    report = read(spark, QUALITY_REPORTS, settings.lake).first()
    assert report is not None and report["status"] == "FAIL" and report["table"] == "silver.run_versions"


def test_the_stream_keeps_its_quality_reports_in_its_own_tables(spark: SparkSession, settings: Settings) -> None:
    gate = stream_gate("entities")
    duplicated = rows.parsed(
        kafka_rows(
            spark,
            [
                event(1, "runs.live", "comet_courier", run(1.0, False), START),
                event(1, "runs.live", "comet_courier", run(1.0, False), START),
            ],
        )
    )
    with pytest.raises(QualityFailure):
        append(RUN_VERSIONS, settings.lake, rows.run_versions(duplicated), gate)
    gate.flush(spark, settings.lake)

    failed = read(spark, STREAM_QUALITY_FAILURES, settings.lake).first()
    assert failed is not None and failed["table"] == "silver.run_versions"
    assert read(spark, STREAM_QUALITY_REPORTS, settings.lake).count() == 1
    assert not exists(spark, QUALITY_REPORTS, settings.lake) and not exists(spark, QUALITY_FAILURES, settings.lake)
