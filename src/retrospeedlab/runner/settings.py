import os
from pathlib import Path
from typing import Annotated, Self

import yaml
from pydantic import Field, NonNegativeInt, PositiveInt, model_validator

from retrospeedlab.search.settings import LocatedPath, SearchSettings, StrictSettings

CONFIG = Path(__file__).with_name("config.yaml")
# private addresses on the WireGuard network, which the runner deploy sets on the Dokku app
KAFKA_BOOTSTRAP = "KAFKA_BOOTSTRAP"
TEMPO_OTLP = "TEMPO_OTLP"


class LabSettings(StrictSettings):
    model: str
    minutes: PositiveInt
    wrap_up_minutes: PositiveInt
    check_minutes: PositiveInt
    git_name: str
    git_email: str
    checks: list[str]
    stagnant_hours: PositiveInt

    @model_validator(mode="after")
    def leaves_time_to_work(self) -> Self:
        if self.wrap_up_minutes >= self.minutes:
            raise ValueError(f"lab.wrap_up_minutes {self.wrap_up_minutes} must be less than lab.minutes {self.minutes}")
        return self


class BanditSettings(StrictSettings):
    enabled: bool
    holdout: Annotated[float, Field(gt=0, lt=1)]


class RunnerSettings(StrictSettings):
    collection: LocatedPath
    working: LocatedPath
    turn_minutes: PositiveInt
    slots: PositiveInt
    policy_slots: NonNegativeInt
    search_restarts: NonNegativeInt
    search: SearchSettings
    bandit: BanditSettings
    lab: LabSettings


def environment(name: str) -> str:
    if name not in os.environ:
        raise RuntimeError(f"Set {name}")
    return os.environ[name]


def load_settings(config: Path) -> RunnerSettings:
    config = config.expanduser().resolve()
    document = yaml.safe_load(config.read_text(encoding="utf-8"))
    document["search"] |= {
        "agent": {"traces": environment(TEMPO_OTLP)},
        "events": {"kafka": environment(KAFKA_BOOTSTRAP)},
    }
    return RunnerSettings.model_validate(document, context=config.parent)
