from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import JSON, DateTime, Integer, String, UniqueConstraint, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from retrospeedlab.utm import utm_link

from ..database import Base
from .dimensions import DIMENSIONS
from .event import WEEKLY

APPROVED = "approved"
PUBLISHED = "published"
FAILED = "failed"
REJECTED = "rejected"
PUBLISHING = "publishing"
WAITING = "waiting"
DAILY_POSTS = 2
DAY = timedelta(days=1)
TAKEN = (APPROVED, PUBLISHING, PUBLISHED)
OWED = (WAITING, REJECTED)
SEPARATOR = "-"


class PromotionDraft(Base):
    __tablename__ = "promotion_drafts"
    __table_args__ = (UniqueConstraint("event", "channel"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    event: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(20))
    game: Mapped[str | None] = mapped_column(String(200))
    channel: Mapped[str] = mapped_column(String(20))
    variant: Mapped[int] = mapped_column(Integer)
    variants: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    facts: Mapped[list[str]] = mapped_column(JSON)
    link: Mapped[str] = mapped_column(String(300))
    media: Mapped[str | None] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20))
    message: Mapped[str | None] = mapped_column(String(40))
    post_id: Mapped[str | None] = mapped_column(String(300))
    url: Mapped[str | None] = mapped_column(String(300))
    error: Mapped[str | None] = mapped_column(String(500))
    decided: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def copy(self) -> dict[str, Any]:
        return self.variants[self.variant]

    @property
    def published_link(self) -> str:
        # Tagged on the way out, so drafts saved before the tags existed are tagged too.
        return utm_link(self.link, self.channel, self.kind, self.content)

    @property
    def content(self) -> str:
        # The copy variant posted, so the lake scores it; drafts saved before the dimensions keep their event.
        dimensions: dict[str, str] = self.copy.get("dimensions", {})
        return SEPARATOR.join(dimensions[name] for name in DIMENSIONS if name in dimensions) or self.event


class PromotionRedraft(Base):
    __tablename__ = "promotion_redrafts"

    event: Mapped[str] = mapped_column(String(200), primary_key=True)


def drafted(session: Session, event: str) -> bool:
    return session.scalars(select(PromotionDraft.id).where(PromotionDraft.event == event)).first() is not None


def taken_today(session: Session, channel: str, now: datetime) -> int:
    counted = select(func.count(PromotionDraft.id)).where(
        PromotionDraft.channel == channel,
        PromotionDraft.kind != WEEKLY,
        PromotionDraft.status.in_(TAKEN),
        PromotionDraft.created > now - DAY,
    )
    return session.scalars(counted).one()


def has_room(session: Session, channel: str, kind: str, now: datetime) -> bool:
    return kind == WEEKLY or taken_today(session, channel, now) < DAILY_POSTS


def next_variant(session: Session, channel: str, variants: int) -> int:
    drafts = session.scalars(select(func.count(PromotionDraft.id)).where(PromotionDraft.channel == channel)).one()
    return drafts % variants
