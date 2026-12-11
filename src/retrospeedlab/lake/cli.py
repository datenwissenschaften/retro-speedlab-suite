import signal
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import FrameType
from typing import Annotated

import typer
from loguru import logger
from pyspark.sql import SparkSession
from pyspark.sql.streaming.query import StreamingQuery
from tenacity import RetryCallState, retry, wait_exponential

from retrospeedlab.lake.batch.jobs import run_job
from retrospeedlab.lake.batch.night import NIGHT_END, NIGHT_START, outside_the_night
from retrospeedlab.lake.chat.watch import watch_chat
from retrospeedlab.lake.relay.producer import relay as run_relay
from retrospeedlab.lake.relay.topics import create_topics
from retrospeedlab.lake.settings import Settings, load_settings
from retrospeedlab.lake.spark.session import spark_session
from retrospeedlab.lake.stream.job import LIVE_QUERY, start

RETRY_MAX_SECONDS = 300
WATCH_SECONDS = 60

app = typer.Typer(no_args_is_help=True, pretty_exceptions_show_locals=False)


def stopping(name: str) -> threading.Event:
    stopped = threading.Event()

    def stop(signum: int, frame: FrameType | None) -> None:
        logger.info(f"Signal {signum}: the {name} stops")
        stopped.set()

    signal.signal(signal.SIGTERM, stop)
    return stopped


@app.command()
def relay(config: Path) -> None:
    settings = load_settings(config)
    create_topics(settings.kafka)
    run_relay(settings, stopping("relay"))


@app.command()
def chat(config: Path) -> None:
    watch_chat(load_settings(config), stopping("chat"))


@app.command()
def topics(config: Path) -> None:
    create_topics(load_settings(config).kafka)


def log_stream_failure(state: RetryCallState) -> None:
    logger.error(f"The stream failed and restarts in {state.next_action.sleep:.0f}s: {state.outcome.exception()!r}")  # pyright: ignore[reportOptionalMemberAccess]


class StreamStalled(RuntimeError):
    pass


def finished_at(query: StreamingQuery, started: datetime) -> datetime:
    progress = query.lastProgress
    if progress is None:
        return started
    return datetime.fromisoformat(progress.timestamp) + timedelta(milliseconds=progress.durationMs["triggerExecution"])


# a query that hangs in a batch never terminates, so awaiting termination alone would wait on it for good
def watch(spark: SparkSession, stall: timedelta) -> None:
    started = datetime.now(UTC)
    while not spark.streams.awaitAnyTermination(WATCH_SECONDS):
        for query in spark.streams.active:
            if query.name == LIVE_QUERY and datetime.now(UTC) - finished_at(query, started) > stall:
                raise StreamStalled(f"The live query finished no batch in {stall}")


@retry(wait=wait_exponential(max=RETRY_MAX_SECONDS), before_sleep=log_stream_failure)
def run_stream(spark: SparkSession, settings: Settings) -> None:
    create_topics(settings.kafka)
    try:
        start(spark, settings)
        watch(spark, timedelta(seconds=settings.stream.live_stall_seconds))
    finally:
        for query in spark.streams.active:
            query.stop()
        spark.streams.resetTerminated()


@app.command()
def stream(config: Path) -> None:
    settings = load_settings(config)
    run_stream(spark_session("lakehouse-stream", settings.spark, settings.lake), settings)


@app.command()
def job(
    name: str,
    config: Path,
    dag: Annotated[str, typer.Option()],
    run_id: Annotated[str, typer.Option()],
) -> None:
    if outside_the_night(name, datetime.now(UTC)):
        raise RuntimeError(f"{name} runs only between {NIGHT_START} and {NIGHT_END} UTC; it started too late tonight")
    settings = load_settings(config)
    spark = spark_session(f"lakehouse-{name}", settings.spark, settings.lake)
    try:
        run_job(spark, settings, name, dag, run_id)
    finally:
        spark.stop()
