from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from pydantic import Field, NonNegativeInt, PositiveFloat, PositiveInt, model_validator

from retrospeedlab.lake.environment import secret
from retrospeedlab.lake.sources.settings import (
    GithubSettings,
    Sources,
    UptimeSettings,
    load_sources,
)
from retrospeedlab.search.settings import StrictSettings

DAYS_PER_WEEK = 7
ConfiguredPath = Annotated[Path, Field(strict=False)]
Share = Annotated[float, Field(gt=0, lt=1)]


class BackendSettings(StrictSettings):
    api_key: str


class KafkaSettings(StrictSettings):
    bootstrap: str
    retention_hours: PositiveInt


class RelaySettings(StrictSettings):
    poll_seconds: PositiveFloat
    batch: PositiveInt
    cursor: ConfiguredPath


class LakeSettings(StrictSettings):
    bronze: str
    serving: str
    checkpoints: ConfiguredPath
    access_key: str
    secret_key: str


class SparkSettings(StrictSettings):
    master: str
    driver_memory: str
    shuffle_partitions: PositiveInt
    jars_dir: ConfiguredPath | None
    packages: list[str]


class StreamSettings(StrictSettings):
    live_trigger_seconds: PositiveInt
    silver_trigger_seconds: PositiveInt
    search_trigger_seconds: PositiveInt
    status_seconds: NonNegativeInt
    live_stall_seconds: PositiveInt


class MiningSettings(StrictSettings):
    working: ConfiguredPath
    min_available_mb: PositiveInt


class BanditSettings(StrictSettings):
    min_share: Share
    days: PositiveInt
    draws: PositiveInt


class EngagementSurface(StrictSettings):
    family: Literal["beta", "gamma"]
    metric: str
    holdout: bool
    catalog: bool


class ExperimentPlanSettings(StrictSettings):
    horizon_weeks: PositiveInt
    minimum_effect: Share
    power: Annotated[float, Field(gt=0.5, lt=1)]
    switch_speedup: Annotated[float, Field(gt=1)]


class EngagementSettings(StrictSettings):
    window_days: PositiveInt
    backfill_hours: PositiveInt
    prior_weight: PositiveFloat
    min_visibility: Share
    draws: PositiveInt
    min_exposures: PositiveInt
    min_hours: PositiveInt
    min_blocks: PositiveInt
    plan: ExperimentPlanSettings
    surfaces: dict[str, EngagementSurface]

    @model_validator(mode="after")
    def horizon_in_window(self) -> "EngagementSettings":
        if self.plan.horizon_weeks * DAYS_PER_WEEK > self.window_days:
            raise ValueError(
                f"A test must decide within its {self.window_days}-day window, not {self.plan.horizon_weeks} weeks"
            )
        return self


class PostgresSettings(StrictSettings):
    host: str
    port: PositiveInt
    name: str
    user: str
    password: str


class Settings(StrictSettings):
    backend: BackendSettings
    kafka: KafkaSettings
    relay: RelaySettings
    lake: LakeSettings
    spark: SparkSettings
    stream: StreamSettings
    mining: MiningSettings
    bandit: BanditSettings
    engagement: EngagementSettings
    experiments_database: PostgresSettings
    sources: Sources


def backend_settings() -> BackendSettings:
    return BackendSettings(api_key=secret("UPLOAD_API_KEY"))


def load_settings(config: Path) -> Settings:
    document: dict[str, Any] = yaml.safe_load(config.read_text(encoding="utf-8"))
    sources = document.pop("sources")
    return Settings.model_validate(
        {
            **document,
            "backend": backend_settings(),
            "lake": {
                **document["lake"],
                "access_key": secret("LAKE_ACCESS_KEY_ID"),
                "secret_key": secret("LAKE_SECRET_ACCESS_KEY"),
            },
            "experiments_database": {
                **document["experiments_database"],
                "password": secret("EXPERIMENTS_DATABASE_PASSWORD"),
            },
            "sources": load_sources(
                GithubSettings(token=secret("GITHUB_TOKEN")),
                UptimeSettings(url=secret("UPTIME_URL")),
                sources["umami"]["dropoff_since"],
            ),
        }
    )
