from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from retrospeedlab import topics

from ..lakehouse.outbox import publish
from .ranking import Mode
from .settings import EngagementSettings

STREAM_EXPOSURES = topics.STREAM_EXPOSURES
NAME_LENGTH = 100


class Exposure(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    surface: Literal["stream_scenes", "stream_clips", "twitch_channel"]
    item: str = Field(min_length=1, max_length=NAME_LENGTH)
    game: str | None = Field(max_length=NAME_LENGTH)
    arm: Mode
    started_at: AwareDatetime
    ended_at: AwareDatetime
    variants: dict[str, str]

    @model_validator(mode="after")
    def lasted(self) -> "Exposure":
        if self.ended_at <= self.started_at:
            raise ValueError("An exposure ends after it starts")
        return self


class Kept(BaseModel):
    kept: bool


def keep(session: Session, settings: EngagementSettings, exposure: Exposure) -> Kept:
    if not settings.switches.stream_signals:
        return Kept(kept=False)
    publish(session, STREAM_EXPOSURES, exposure.surface, exposure.model_dump(mode="json"))
    session.commit()
    return Kept(kept=True)
