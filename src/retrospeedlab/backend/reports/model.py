from datetime import datetime

from pydantic import BaseModel, ConfigDict
from sqlalchemy import JSON, DateTime, String, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base, utc_now


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("game", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game: Mapped[str] = mapped_column(String(200), index=True)
    name: Mapped[str] = mapped_column(String(200))
    headline: Mapped[str] = mapped_column(String(200))
    lines: Mapped[list[str]] = mapped_column(JSON)
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


def game_reports(session: Session, game: str | None) -> list[Report]:
    return list(session.scalars(select(Report).where(Report.game == game).order_by(Report.name.desc())))


class ReportSource(BaseModel):
    title: str
    text: str


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    game: str
    name: str
    headline: str
    lines: list[str]
    created: datetime
    updated: datetime
