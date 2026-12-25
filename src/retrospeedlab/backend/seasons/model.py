from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel
from sqlalchemy import JSON, DateTime, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from ..highscores.model import NAME_LENGTH, Board


class SeasonRun(Base):
    __tablename__ = "season_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    game: Mapped[str] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(32))
    discord_id: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(NAME_LENGTH))
    frames: Mapped[int]
    set_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class ArchivedBoard(Base):
    __tablename__ = "season_boards"
    __table_args__ = (UniqueConstraint("season", "game"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    season: Mapped[str] = mapped_column(String(7))
    game: Mapped[str] = mapped_column(String(200))
    board: Mapped[dict[str, Any]] = mapped_column(JSON)


class AnnouncedChallenge(Base):
    __tablename__ = "announced_challenges"

    id: Mapped[int] = mapped_column(primary_key=True)
    week: Mapped[str] = mapped_column(String(8), unique=True)


class CrownedSeason(Base):
    __tablename__ = "crowned_seasons"

    id: Mapped[int] = mapped_column(primary_key=True)
    season: Mapped[str] = mapped_column(String(7), unique=True)


BonusTheme = Literal["Ice caverns", "Lava forge", "Sky ruins", "Neon city", "Haunted woods", "Sunken temple"]


class SeasonTheme(Base):
    __tablename__ = "season_themes"

    id: Mapped[int] = mapped_column(primary_key=True)
    season: Mapped[str] = mapped_column(String(7), unique=True)
    theme: Mapped[str] = mapped_column(String(40))


class ThemePick(BaseModel):
    theme: BonusTheme


class Credit(BaseModel):
    name: str
    won: int
    boards: int
    theme: str | None


class Season(BaseModel):
    season: str
    starts: datetime
    ends: datetime
    boards: list[Board]
    champion: Credit | None


class Winner(BaseModel):
    week: str
    game: str
    title: str
    name: str
    seconds: float
    ai_seconds: float | None


class Daily(BaseModel):
    number: int
    day: date
    ends: datetime
    board: Board


class Challenge(BaseModel):
    week: str
    starts: datetime
    ends: datetime
    board: Board
    previous: Winner | None
