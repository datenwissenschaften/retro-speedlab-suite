from pathlib import Path
from typing import Any

import pytest
from py4j.protocol import Py4JJavaError
from pyspark.sql import SparkSession
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.lake.batch import jobs
from retrospeedlab.lake.batch.jobs import Job, run_job
from retrospeedlab.lake.lake.catalog import EVENTS, PLATFORM_JOBS
from retrospeedlab.lake.lake.tables import read
from retrospeedlab.lake.quality.gate import Gate
from retrospeedlab.lake.settings import Settings
from tests.lake.test_pipeline import events, stream_events

scenarios("features/job_errors.feature")

FAILING = "reads-events"
TIMED_OUT = "times-out"
CORRUPTED = slice(4, 64)


@given("bronze.events holds a file whose bytes no longer match its checksum")
def corrupted_events(spark: SparkSession, settings: Settings) -> None:
    stream_events(spark, settings, events())
    part = next(Path(EVENTS.location(settings.lake)).rglob("part-*.parquet"))
    data = bytearray(part.read_bytes())
    data[CORRUPTED] = bytes(byte ^ 0xFF for byte in data[CORRUPTED])
    part.write_bytes(bytes(data))


@when("a job that reads bronze.events fails")
def failing_job(spark: SparkSession, settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    def reads_events(spark: SparkSession, settings: Settings, gate: Gate) -> int:
        return read(spark, EVENTS, settings.lake).groupBy("topic", "payload").count().count()

    job: Job = reads_events
    monkeypatch.setitem(jobs.JOBS, FAILING, job)
    with pytest.raises(Py4JJavaError):
        run_job(spark, settings, FAILING, "lakehouse_hourly", "run-1")


@given("a job that waits on a future which failed with a timeout", target_fixture="job_name")
def timing_out(monkeypatch: pytest.MonkeyPatch) -> str:
    def waits(spark: SparkSession, settings: Settings, gate: Gate) -> int:
        jvm: Any = spark.sparkContext._jvm  # pyright: ignore[reportPrivateUsage]
        concurrent = jvm.java.util.concurrent
        return concurrent.CompletableFuture.failedFuture(concurrent.TimeoutException()).get()

    job: Job = waits
    monkeypatch.setitem(jobs.JOBS, TIMED_OUT, job)
    return TIMED_OUT


@when("the job fails")
def job_fails(spark: SparkSession, settings: Settings, job_name: str) -> None:
    with pytest.raises(Py4JJavaError):
        run_job(spark, settings, job_name, "lakehouse_hourly", "run-1")


@then(parsers.parse("the job's recorded error starts with {cause}"))
def recorded_error(spark: SparkSession, settings: Settings, cause: str) -> None:
    recorded = read(spark, PLATFORM_JOBS, settings.lake).collect()
    assert recorded[0]["error"].startswith(cause)
