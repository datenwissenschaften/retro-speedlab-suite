import subprocess
import sys
import time
from concurrent.futures import Future
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from confluent_kafka.cimpl import NewTopic
from pyspark.sql import DataFrame, SparkSession
from tenacity import stop_after_attempt, wait_none
from typer.testing import CliRunner

from retrospeedlab.lake import cli
from retrospeedlab.lake.relay import topics
from retrospeedlab.lake.settings import Settings
from retrospeedlab.lake.stream.job import LIVE_QUERY
from retrospeedlab.lake.stream.rows import LIVE_TOPIC
from retrospeedlab.topics import BACKEND_TOPICS, SEARCH_TOPICS

NEW_TOPIC = "articles.metrics"


class Broker:
    def __init__(self, existing: set[str]) -> None:
        self.topics = existing
        self.created: list[NewTopic] = []

    def admin(self, config: dict[str, str]) -> "Broker":
        return self

    def list_topics(self, timeout: float) -> SimpleNamespace:
        return SimpleNamespace(topics={name: None for name in self.topics})

    def create_topics(self, new_topics: list[NewTopic]) -> dict[str, Future[None]]:
        futures: dict[str, Future[None]] = {}
        for new_topic in new_topics:
            self.topics.add(new_topic.topic)
            self.created.append(new_topic)
            futures[new_topic.topic] = Future()
            futures[new_topic.topic].set_result(None)
        return futures


def test_the_stream_creates_a_new_topic_on_the_broker_before_it_subscribes(
    monkeypatch: pytest.MonkeyPatch, settings: Settings, tmp_path: Path
) -> None:
    subscribed = [LIVE_TOPIC, *BACKEND_TOPICS, *SEARCH_TOPICS]
    broker = Broker({name for name in subscribed if name != NEW_TOPIC})
    missing_at_start: list[set[str]] = []

    def start(spark: MagicMock, started: Settings) -> None:
        missing_at_start.append(set(subscribed) - broker.topics)

    monkeypatch.setattr(topics, "AdminClient", broker.admin)
    monkeypatch.setattr(cli, "load_settings", MagicMock(return_value=settings))
    monkeypatch.setattr(cli, "spark_session", MagicMock())
    monkeypatch.setattr(cli, "start", start)

    result = CliRunner().invoke(cli.app, ["stream", str(tmp_path / "config.yaml")])

    assert result.exit_code == 0, result.output
    assert missing_at_start == [set()]
    assert [new_topic.topic for new_topic in broker.created] == [NEW_TOPIC]
    retention_ms = str(settings.kafka.retention_hours * topics.MILLISECONDS_PER_HOUR)
    assert broker.created[0].config == {"retention.ms": retention_ms, "compression.type": "zstd"}


def test_a_night_job_that_starts_after_the_night_fails_so_airflow_reports_it(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[Path] = []

    def late(name: str, moment: datetime) -> bool:
        return name == "maintenance"

    monkeypatch.setattr(cli, "outside_the_night", late)
    monkeypatch.setattr(cli, "load_settings", started.append)
    arguments = ["job", "maintenance", "config.yaml", "--dag", "lakehouse_nightly", "--run-id", "scheduled__1"]

    result = CliRunner().invoke(cli.app, arguments)

    assert result.exit_code != 0
    assert "only between" in str(result.exception)
    assert started == []


def test_the_stream_runs_again_after_a_query_failed(
    monkeypatch: pytest.MonkeyPatch, spark: SparkSession, settings: Settings
) -> None:
    attempts: list[int] = []

    def fail(batch: DataFrame, batch_id: int) -> None:
        raise RuntimeError("the batch failed")

    def start(started: SparkSession, start_settings: Settings) -> None:
        attempts.append(len(attempts))
        writer = started.readStream.format("rate").load().writeStream
        if len(attempts) == 1:
            writer.foreachBatch(fail).start()
        else:
            writer.format("noop").trigger(once=True).start()

    monkeypatch.setattr(cli, "create_topics", MagicMock())
    monkeypatch.setattr(cli, "start", start)

    cli.run_stream.retry_with(wait=wait_none(), stop=stop_after_attempt(3))(spark, settings)  # pyright: ignore[reportFunctionMemberAccess]

    assert attempts == [0, 1]


def test_the_stream_runs_again_when_the_live_query_hangs(
    monkeypatch: pytest.MonkeyPatch, spark: SparkSession, settings: Settings
) -> None:
    attempts: list[int] = []

    def hang(batch: DataFrame, batch_id: int) -> None:
        time.sleep(5)

    def start(started: SparkSession, start_settings: Settings) -> None:
        attempts.append(len(attempts))
        writer = started.readStream.format("rate").load().writeStream.trigger(once=True)
        if len(attempts) == 1:
            writer.queryName(LIVE_QUERY).foreachBatch(hang).start()
        else:
            writer.format("noop").start()

    monkeypatch.setattr(cli, "create_topics", MagicMock())
    monkeypatch.setattr(cli, "start", start)
    monkeypatch.setattr(cli, "WATCH_SECONDS", 1)
    stalling = settings.model_copy(update={"stream": settings.stream.model_copy(update={"live_stall_seconds": 2})})

    cli.run_stream.retry_with(wait=wait_none(), stop=stop_after_attempt(3))(spark, stalling)  # pyright: ignore[reportFunctionMemberAccess]

    assert attempts == [0, 1]


# The lakehouse image installs only the lake extra, which has no deltalake: only the backend reads Delta tables with it.
def test_the_lakehouse_starts_without_the_backends_deltalake() -> None:
    blocked = "import sys; sys.modules['deltalake'] = None; import retrospeedlab.lake.cli"

    started = subprocess.run([sys.executable, "-c", blocked], capture_output=True, text=True, check=False)

    assert started.returncode == 0, started.stderr
