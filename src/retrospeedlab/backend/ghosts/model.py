from pydantic import BaseModel, Field
from sqlalchemy import Index, String
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from ..highscores.model import MAX_FRAMES

MAX_LEVEL = 999
MAX_AREA = 65535
MIN_COORDINATE, MAX_COORDINATE = -32768, 32767


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (Index("ix_attempts_game_level", "game", "level"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game: Mapped[str] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(32))
    level: Mapped[int]
    area: Mapped[int]
    x: Mapped[int]
    y: Mapped[int]
    frame: Mapped[int]
    died: Mapped[bool]
    player_id: Mapped[int | None] = mapped_column(index=True)


class PlayedAttempt(BaseModel):
    version: str = Field(max_length=32)
    level: int = Field(ge=0, le=MAX_LEVEL)
    area: int = Field(ge=0, le=MAX_AREA)
    x: int = Field(ge=MIN_COORDINATE, le=MAX_COORDINATE)
    y: int = Field(ge=MIN_COORDINATE, le=MAX_COORDINATE)
    frame: int = Field(gt=0, le=MAX_FRAMES)
    died: bool


class DeathSpot(BaseModel):
    area: int
    x: int
    y: int
    name: str


class GhostRun(BaseModel):
    name: str
    frames: int
    inputs: str
