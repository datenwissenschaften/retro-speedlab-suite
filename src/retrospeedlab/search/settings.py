from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Self

import yaml
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
    PrivateAttr,
    ValidationInfo,
    model_validator,
)

from retrospeedlab.engine.collection import cartridge_name, listed, load_collection
from retrospeedlab.engine.video import Encoder


class StrictSettings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1)


def _located(path: Path, info: ValidationInfo) -> Path:
    if not isinstance(info.context, Path):
        raise TypeError("A configured path resolves against the folder of its configuration file")
    return (info.context / path.expanduser()).resolve()


LocatedPath = Annotated[Path, Field(strict=False), AfterValidator(_located)]


def load_settings_file[Settings: BaseModel](model: type[Settings], config: Path) -> Settings:
    config = config.expanduser().resolve()
    return model.model_validate(yaml.safe_load(config.read_text(encoding="utf-8")), context=config.parent)


@dataclass(frozen=True, slots=True)
class GameSettings:
    id: str
    number: int
    title: str
    version: str
    collection: str
    cartridge: str


class PathSettings(StrictSettings):
    collection: LocatedPath
    models: LocatedPath
    cache: LocatedPath
    lab_run: LocatedPath


class TrainingSettings(StrictSettings):
    game: str


class AgentSettings(StrictSettings):
    traces: str | None


class EventSettings(StrictSettings):
    kafka: str | None


class UISettings(StrictSettings):
    enable: bool
    release: str


class LiveUISettings(UISettings):
    live: bool


class VideoSettings(StrictSettings):
    encoder: Annotated[Encoder, Field(strict=False)]
    max_encoders: PositiveInt


class WorkerSettings(StrictSettings):
    scouts: PositiveInt
    backtrackers: NonNegativeInt
    beam_scouts: NonNegativeInt
    vision_scouts: NonNegativeInt
    polishers: PositiveInt


class SpeedrunSettings(WorkerSettings):
    segment_seconds: PositiveFloat
    policy_emulators: PositiveInt


class SearchTurn(StrictSettings):
    index: NonNegativeInt
    arm: str


class GameSpeedrunSettings(SpeedrunSettings):
    policy: bool
    turn: SearchTurn | None


class SearchSettings(StrictSettings):
    agent: AgentSettings
    events: EventSettings
    ui: UISettings
    video: VideoSettings
    speedrun: SpeedrunSettings


class SearchConfig(StrictSettings):
    paths: PathSettings
    training: TrainingSettings
    agent: AgentSettings
    events: EventSettings
    ui: LiveUISettings
    video: VideoSettings
    speedrun: GameSpeedrunSettings
    _game: GameSettings = PrivateAttr()

    @model_validator(mode="after")
    def listed_game(self) -> Self:
        collection, slug = self.paths.collection, self.training.game
        games = load_collection(collection)
        game = listed(games, slug)
        cartridge = cartridge_name(collection, slug)
        self._game = GameSettings(game.slug, game.number, game.title, game.version, games.title, cartridge)
        return self

    @property
    def game(self) -> GameSettings:
        return self._game


def load_config(config: Path) -> SearchConfig:
    return load_settings_file(SearchConfig, config)
