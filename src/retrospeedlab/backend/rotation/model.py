from datetime import datetime
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

MAX_TURNS = 100
MAX_TURN_GAMES = 8
GameSlug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,100}$")]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ScheduledTurn(Frozen):
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    best_runs: bool
    games: Annotated[list[GameSlug], Field(min_length=1, max_length=MAX_TURN_GAMES)]


class Schedule(Frozen):
    turns: Annotated[list[ScheduledTurn], Field(min_length=1, max_length=MAX_TURNS)]


class PublishedSchedule(Frozen):
    published_at: AwareDatetime
    schedule: Schedule


class StreamGame(Frozen):
    slug: str
    title: str


class Show(Frozen):
    starts_at: datetime
    ends_at: datetime
    best_runs: bool
    featured: StreamGame | None
    games: list[StreamGame]


class StreamSchedule(Frozen):
    published_at: datetime
    paused: bool
    shows: list[Show]
