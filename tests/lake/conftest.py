import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pyspark.sql import DataFrame, SparkSession

from retrospeedlab.lake.settings import (
    BackendSettings,
    BanditSettings,
    EngagementSettings,
    EngagementSurface,
    ExperimentPlanSettings,
    KafkaSettings,
    LakeSettings,
    MiningSettings,
    PostgresSettings,
    RelaySettings,
    Settings,
    SparkSettings,
    StreamSettings,
)
from retrospeedlab.lake.sources.http import sent
from retrospeedlab.lake.sources.settings import (
    BugsinkSettings,
    DiscordSettings,
    GithubSettings,
    Sources,
    StreamElementsSettings,
    TwitchSettings,
    UmamiSettings,
    UptimeSettings,
    YoutubeSettings,
)
from retrospeedlab.lake.spark.session import spark_session
from retrospeedlab.lake.stream.rows import KAFKA_ROW

FIXTURES = Path(__file__).parent / "fixtures"
DELTA = "io.delta:delta-spark_4.1_2.13:4.4.1"
DROPOFF_SINCE = datetime(2026, 11, 16, 10, tzinfo=UTC)


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def lake_settings(root: Path) -> LakeSettings:
    return LakeSettings(
        bronze=str(root / "bronze"),
        serving=str(root / "serving"),
        checkpoints=root / "checkpoints",
        access_key="test",
        secret_key="test",
    )


@pytest.fixture(autouse=True)
def no_retry_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    waited: list[float] = []
    monkeypatch.setattr(sent.retry, "sleep", waited.append)


@pytest.fixture(scope="session")
def spark(tmp_path_factory: pytest.TempPathFactory) -> Iterator[SparkSession]:
    settings = SparkSettings(
        master="local[1]", driver_memory="3g", shuffle_partitions=1, jars_dir=None, packages=[DELTA]
    )
    session = spark_session("lakehouse-tests", settings, lake_settings(tmp_path_factory.mktemp("unused")))
    yield session
    session.stop()


def source_settings() -> Sources:
    return Sources(
        github=GithubSettings(token="token"),
        uptime=UptimeSettings(url="https://uptime.test"),
        twitch=TwitchSettings(client_id="id", client_secret="secret"),
        discord=DiscordSettings(token="token", channel="1"),
        umami=UmamiSettings(
            url="https://umami.test/api",
            username="user",
            password="password",
            website="site",
            dropoff_since=DROPOFF_SINCE,
        ),
        bugsink=BugsinkSettings(url="https://bugsink.test/api", token="token"),
        streamelements=StreamElementsSettings(token="token"),
        youtube=YoutubeSettings(client_id="client", client_secret="secret", refresh_token="refresh"),
    )


def engagement_settings() -> EngagementSettings:
    beta = EngagementSurface(family="beta", metric="click_rate", holdout=True, catalog=True)
    gamma = EngagementSurface(family="gamma", metric="chat_per_minute", holdout=True, catalog=False)
    return EngagementSettings(
        window_days=28,
        backfill_hours=2,
        prior_weight=10,
        min_visibility=0.3,
        draws=2000,
        min_exposures=200,
        min_hours=3,
        min_blocks=3,
        plan=ExperimentPlanSettings(horizon_weeks=4, minimum_effect=0.2, power=0.8, switch_speedup=2),
        surfaces={"home_games": beta, "stream_scenes": gamma},
    )


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        backend=BackendSettings(api_key="key"),
        kafka=KafkaSettings(
            bootstrap="kafka:9092",
            retention_hours=168,
        ),
        relay=RelaySettings(poll_seconds=1, batch=2, cursor=tmp_path / "cursor"),
        lake=lake_settings(tmp_path),
        spark=SparkSettings(master="local[1]", driver_memory="1g", shuffle_partitions=1, jars_dir=None, packages=[]),
        mining=MiningSettings(
            working=tmp_path / "working",
            min_available_mb=1,
        ),
        stream=StreamSettings(
            live_trigger_seconds=2,
            silver_trigger_seconds=60,
            search_trigger_seconds=60,
            status_seconds=0,
            live_stall_seconds=600,
        ),
        bandit=BanditSettings(min_share=0.1, days=14, draws=2000),
        engagement=engagement_settings(),
        experiments_database=PostgresSettings(
            host="postgres", port=5432, name="experiments", user="lakehouse", password="pw"
        ),
        sources=source_settings(),
    )


def event(event_id: int, topic: str, key: str, payload: dict[str, Any], at: datetime) -> dict[str, Any]:
    return {"id": event_id, "topic": topic, "key": key, "at": at.isoformat(), "payload": payload}


def kafka_rows(spark: SparkSession, events: list[dict[str, Any]]) -> DataFrame:
    rows = [(json.dumps(item).encode("utf-8"), 0, offset, datetime.now(UTC)) for offset, item in enumerate(events)]
    return spark.createDataFrame(rows, KAFKA_ROW)
