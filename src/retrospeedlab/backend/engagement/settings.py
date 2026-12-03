from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, PositiveInt, model_validator

from retrospeedlab.experiments import Scope

SETTINGS_FILE = Path(__file__).resolve().parents[1] / "engagement.yaml"
SITE_EXPERIMENTS = "site_experiments"
STREAM_EXPERIMENTS = "stream_experiments"


class SurfaceScope(StrEnum):
    VISIT = "visit"
    PERIOD = "period"
    TURN = "turn"


SCOPE_SWITCHES = {Scope.VISIT: SITE_EXPERIMENTS, Scope.TIME: STREAM_EXPERIMENTS}


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Switches(Frozen):
    home: bool
    games_site: bool
    stream: bool
    runner: bool
    promotion: bool
    site_experiments: bool
    stream_experiments: bool
    stream_signals: bool
    twitch_channel: bool


class Surface(Frozen):
    switch: str
    scope: SurfaceScope


class EngagementSettings(Frozen):
    switches: Switches
    featured_floor: float = Field(gt=0, le=1)
    stale_hours: PositiveInt
    surfaces: dict[str, Surface]

    @model_validator(mode="after")
    def known_switches(self) -> "EngagementSettings":
        unknown = {surface.switch for surface in self.surfaces.values()} - set(Switches.model_fields)
        if unknown:
            raise ValueError(f"No switch is called {', '.join(sorted(unknown))}")
        return self

    def on(self, switch: str) -> bool:
        return self.switches.model_dump()[switch]


def load_engagement(path: Path) -> EngagementSettings:
    return EngagementSettings.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


ENGAGEMENT = load_engagement(SETTINGS_FILE)
