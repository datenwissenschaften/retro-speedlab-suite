from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from ..database import Base, utc_now

Outcome = Literal["rejected", "notes", "deployed"]


class LabRunProgress(Base):
    __tablename__ = "lab_run_progress"

    id: Mapped[int] = mapped_column(primary_key=True)
    lab_run_id: Mapped[int] = mapped_column(ForeignKey("lab_runs.id"), unique=True)
    progressed: Mapped[bool] = mapped_column(Boolean)
    hours: Mapped[float | None] = mapped_column(Float)
    seconds: Mapped[float] = mapped_column(Float)


class LabRun(Base):
    __tablename__ = "lab_runs"
    __table_args__ = (UniqueConstraint("game", "stamp"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game: Mapped[str] = mapped_column(String(200), index=True)
    major: Mapped[int] = mapped_column(Integer)
    stamp: Mapped[str] = mapped_column(String(40))
    outcome: Mapped[str] = mapped_column(String(20))
    cost_usd: Mapped[float] = mapped_column(Float)
    minutes: Mapped[float] = mapped_column(Float)
    turns: Mapped[int] = mapped_column(Integer)
    subagents: Mapped[int] = mapped_column(Integer)
    commits: Mapped[int] = mapped_column(Integer)
    tool_errors: Mapped[int] = mapped_column(Integer)
    timeline: Mapped[dict[str, Any]] = mapped_column(JSON)
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    progress: Mapped[LabRunProgress | None] = relationship(lazy="selectin")


def find(session: Session, game: str, stamp: str) -> LabRun | None:
    return session.scalars(select(LabRun).where(LabRun.game == game, LabRun.stamp == stamp)).one_or_none()


class Block(BaseModel):
    lane: int
    start: float
    end: float
    name: str
    failed: bool


class Handoff(BaseModel):
    at: float
    source: int
    target: int


class Timeline(BaseModel):
    lanes: list[str]
    blocks: list[Block]
    handoffs: list[Handoff]


class LabRunSource(BaseModel):
    outcome: Outcome
    cost_usd: float
    minutes: float
    turns: int
    subagents: int
    commits: int
    tool_errors: int
    timeline: Timeline


class Progress(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    progressed: bool
    hours: float | None
    seconds: float


class LabRunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    game: str
    stamp: str
    outcome: Outcome
    cost_usd: float
    minutes: float
    turns: int
    subagents: int
    commits: int
    tool_errors: int
    progress: Progress | None


class LabRunResponse(LabRunSummary):
    timeline: Timeline
