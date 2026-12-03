from pathlib import Path
from typing import Annotated, Self

from pydantic import Field, NonNegativeInt, PositiveInt, model_validator

from retrospeedlab.search.settings import LocatedPath, SearchSettings, StrictSettings, load_settings_file

CONFIG = Path(__file__).with_name("config.yaml")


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


def load_settings(config: Path) -> RunnerSettings:
    return load_settings_file(RunnerSettings, config)
