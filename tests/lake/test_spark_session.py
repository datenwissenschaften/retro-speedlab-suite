import os
from pathlib import Path
from typing import Any

from pyspark.sql import SparkSession

from retrospeedlab.lake.spark.session import ENVIRONMENT_CREDENTIALS, lake_options
from retrospeedlab.lake.stream import rows
from retrospeedlab.lake.stream.job import LIVE_QUERY, SCHEDULER_POOL, pooled
from tests.lake.conftest import lake_settings


def test_a_stalled_upload_to_the_lake_is_given_up_and_retried_after_two_minutes(tmp_path: Path) -> None:
    options = lake_options(lake_settings(tmp_path))

    assert options["spark.hadoop.fs.s3a.connection.part.upload.timeout"] == "2m"


def test_a_dead_connection_to_the_lake_is_given_up_and_retried_after_a_minute(tmp_path: Path) -> None:
    options = lake_options(lake_settings(tmp_path))

    assert options["spark.hadoop.fs.s3a.connection.timeout"] == "60s"


def test_the_lake_keys_reach_spark_through_the_environment_and_never_its_command_line(
    spark: SparkSession, tmp_path: Path
) -> None:
    lake = lake_settings(tmp_path)
    options = lake_options(lake)

    assert options["spark.hadoop.fs.s3a.aws.credentials.provider"] == ENVIRONMENT_CREDENTIALS
    assert not [key for key in options if key.endswith((".access.key", ".secret.key"))]
    assert os.environ["AWS_ACCESS_KEY_ID"] == lake.access_key
    assert os.environ["AWS_SECRET_ACCESS_KEY"] == lake.secret_key


def test_each_streaming_query_runs_its_batches_in_its_own_fair_pool(spark: SparkSession) -> None:
    events = spark.createDataFrame([], rows.KAFKA_ROW)

    pooled(LIVE_QUERY, events)

    assert spark.conf.get("spark.scheduler.mode") == "FAIR"
    assert spark.sparkContext.getLocalProperty(SCHEDULER_POOL) == LIVE_QUERY


def test_a_slow_parquet_read_waits_for_the_disk_instead_of_failing_after_five_minutes(spark: SparkSession) -> None:
    jvm: Any = spark.sparkContext._jvm  # pyright: ignore[reportPrivateUsage]
    context: Any = spark.sparkContext._jsc  # pyright: ignore[reportPrivateUsage]
    options = jvm.org.apache.parquet.HadoopReadOptions.builder(context.hadoopConfiguration()).build()

    assert not options.useHadoopVectoredIo()
