from datetime import date, datetime

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, LargeBinary, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base

FRAME_RATE = 60.0
MAX_FRAMES = 60 * 60 * 60
BASE64_PER_BYTE = 4 / 3
NAME_LENGTH = 100


class Highscore(Base):
    __tablename__ = "highscores"
    __table_args__ = (UniqueConstraint("game", "version", "discord_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game: Mapped[str] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(32))
    discord_id: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(NAME_LENGTH))
    frames: Mapped[int]
    inputs: Mapped[bytes] = mapped_column(LargeBinary)
    set_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# a lost run keeps its own table, so no board, season, ghost or share card that reads won runs picks it up
class LevelRun(Base):
    __tablename__ = "level_runs"
    __table_args__ = (UniqueConstraint("game", "version", "discord_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game: Mapped[str] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(32))
    discord_id: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(NAME_LENGTH))
    level: Mapped[int]
    frames: Mapped[int]
    inputs: Mapped[bytes] = mapped_column(LargeBinary)
    set_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PlayedRun(BaseModel):
    version: str = Field(max_length=32)
    frames: int = Field(gt=0, le=MAX_FRAMES)
    inputs: str = Field(max_length=int(MAX_FRAMES * BASE64_PER_BYTE) + 4)


class VerifiedRun(BaseModel):
    game: str
    version: str
    frames: int
    inputs: bytes


class ReachedRun(BaseModel):
    game: str
    version: str
    level: int
    frames: int
    inputs: bytes


class ReachedLevel(BaseModel):
    outcome: str
    level: int
    sign_in: str | None


class SavedRun(BaseModel):
    outcome: str
    place: int
    run: str


class Claim(BaseModel):
    frames: int
    seconds: float
    sign_in: str | None
    saved: SavedRun | None


class BoardEntry(BaseModel):
    place: int
    name: str
    ai: bool
    frames: int
    seconds: float


class LevelEntry(BaseModel):
    place: int
    name: str
    level: int
    frames: int
    seconds: float


class PlayCounts(BaseModel):
    campaign: int
    endless: int
    won: int


class HumanPlays(BaseModel):
    last_day: PlayCounts
    last_week: PlayCounts
    all_time: PlayCounts
    counted_at: datetime


class Board(BaseModel):
    game: str
    title: str
    version: str
    released: date
    frame_rate: float
    humans: int
    entries: list[BoardEntry]
    # lost runs below every win; the season archives saved before them hold no levels
    levels: list[LevelEntry] = []
    ai_splits: list[float]
    plays: HumanPlays | None
    itch_plays: HumanPlays | None
