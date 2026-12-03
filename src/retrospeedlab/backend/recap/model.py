from datetime import datetime

from sqlalchemy import JSON, DateTime, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base

ID_LENGTH = 32
CHOICE_LENGTH = 16


class RecapPost(Base):
    __tablename__ = "recap_posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    channel: Mapped[str] = mapped_column(String(ID_LENGTH))
    message: Mapped[str] = mapped_column(String(ID_LENGTH))
    posted: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    hour: Mapped[int]
    sections: Mapped[list[str]] = mapped_column(JSON)
    form: Mapped[str] = mapped_column(String(CHOICE_LENGTH))
    emoji: Mapped[str] = mapped_column(String(CHOICE_LENGTH))
    facts: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    emojis: Mapped[dict[str, int] | None] = mapped_column(JSON)
    reactors: Mapped[int | None]
    replies: Mapped[int | None]
    score: Mapped[int | None]
    measured: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def last_post(session: Session) -> RecapPost | None:
    return session.scalars(select(RecapPost).order_by(RecapPost.posted.desc()).limit(1)).one_or_none()


def scored(session: Session) -> list[RecapPost]:
    return list(session.scalars(select(RecapPost).where(RecapPost.score.is_not(None))))
