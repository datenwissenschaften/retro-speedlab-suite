import asyncio
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import chain, count
from zoneinfo import ZoneInfo

from loguru import logger
from sqlalchemy import DateTime, ForeignKey, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..autonomy.switch import paused
from ..database import Base, as_utc, engine, utc_now
from .drafts import APPROVED, DAILY_POSTS, DAY, PUBLISHED, PUBLISHING, PromotionDraft
from .event import WEEKLY
from .hours import BestHour, best_hour
from .publisher import Publisher, published_today
from .settings import BLUESKY, YOUTUBE

OWNER_TIME = ZoneInfo("Africa/Johannesburg")
HOUR = timedelta(hours=1)
PUBLISH_CHECK_SECONDS = 60
QUEUED = (APPROVED, PUBLISHING)
# A busy pool or a lost database passes; the next check publishes what is still due.
DATABASE_BUSY = (PoolTimeout, OperationalError)


class PromotionSchedule(Base):
    __tablename__ = "promotion_schedules"

    draft_id: Mapped[int] = mapped_column(ForeignKey("promotion_drafts.id"), primary_key=True)
    publish_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


@dataclass(frozen=True, slots=True)
class Slot:
    at: datetime
    reason: str

    @property
    def told(self) -> str:
        return f"goes out {self.at.astimezone(OWNER_TIME):%a %H:%M %Z}, {self.reason}"


def slots(best: BestHour | None, now: datetime) -> Iterator[datetime]:
    if best is None:
        top = now.replace(minute=0, second=0, microsecond=0)
        return chain([now], (top + HOUR * hours for hours in count(1)))
    today = now.replace(hour=best.hour, minute=0, second=0, microsecond=0)
    first = today if today >= now else today + DAY
    return (first + DAY * days for days in count())


def taken(session: Session, draft: PromotionDraft, now: datetime) -> list[datetime]:
    same_channel = (PromotionDraft.channel == draft.channel, PromotionDraft.kind != WEEKLY)
    published = select(PromotionDraft.published).where(
        *same_channel, PromotionDraft.status == PUBLISHED, PromotionDraft.published > now - DAY
    )
    queued = (
        select(PromotionSchedule.publish_at)
        .join(PromotionDraft, PromotionDraft.id == PromotionSchedule.draft_id)
        .where(*same_channel, PromotionDraft.status.in_(QUEUED), PromotionDraft.id != draft.id)
    )
    return [as_utc(moment) for moment in chain(session.scalars(published), session.scalars(queued))]


def free(slot: datetime, occupied: list[datetime]) -> bool:
    return sum(slot - DAY < moment < slot + DAY for moment in occupied) < DAILY_POSTS


def reason(best: BestHour | None, channel: str) -> str:
    if best is None:
        return f"as soon as the daily cap allows: no {channel} post has a day of engagement measured yet"
    if not best.measured:
        return f"a less tried hour, for serendipity, after {best.posts} measured {channel} posts"
    return f"the most engaging hour of {best.posts} measured {channel} posts"


def schedule(session: Session, draft_id: int, now: datetime) -> Slot:
    draft = session.get_one(PromotionDraft, draft_id)
    best = best_hour(session, draft.channel)
    occupied = [] if draft.kind == WEEKLY else taken(session, draft, now)
    at = next(slot for slot in slots(best, now) if free(slot, occupied))
    session.merge(PromotionSchedule(draft_id=draft.id, publish_at=at))
    session.commit()
    logger.info(f"Promotion: draft {draft.id} goes to {draft.channel} at {at:%Y-%m-%d %H:%M} UTC")
    return Slot(at, reason(best, draft.channel))


def unscheduled(session: Session) -> list[int]:
    waiting = (
        select(PromotionDraft.id)
        .outerjoin(PromotionSchedule, PromotionSchedule.draft_id == PromotionDraft.id)
        .where(PromotionDraft.status == APPROVED, PromotionSchedule.draft_id.is_(None))
    )
    return list(session.scalars(waiting))


def due(session: Session, now: datetime) -> list[PromotionDraft]:
    ready = (
        select(PromotionDraft)
        .join(PromotionSchedule, PromotionSchedule.draft_id == PromotionDraft.id)
        .where(PromotionDraft.status == APPROVED, PromotionSchedule.publish_at <= now)
        .where(PromotionDraft.channel != YOUTUBE)
        .order_by(PromotionSchedule.publish_at)
    )
    return list(session.scalars(ready))


def capped(session: Session, draft: PromotionDraft, now: datetime) -> bool:
    return draft.kind != WEEKLY and published_today(session, draft.channel, now) >= DAILY_POSTS


def requeue(session: Session, draft_id: int, why: str) -> None:
    logger.info(f"Promotion: {why}, draft {draft_id} {schedule(session, draft_id, utc_now()).told}")


async def publish_due(publisher: Publisher) -> None:
    with Session(engine) as session:
        if paused(session):
            return
        for draft_id in unscheduled(session):
            requeue(session, draft_id, "unscheduled")
        for draft in due(session, utc_now()):
            if draft.channel == BLUESKY and not publisher.settings.bluesky_autopublish:
                continue
            if capped(session, draft, utc_now()):
                requeue(session, draft.id, f"{draft.channel} had {DAILY_POSTS} posts today")
                continue
            await publisher.publish(draft.id)


async def publish_regularly(publisher: Publisher) -> None:
    while True:
        try:
            await publish_due(publisher)
        except DATABASE_BUSY as error:
            logger.error(f"Promotion: due drafts wait for the next check, the database did not answer: {error!r}")
        await asyncio.sleep(PUBLISH_CHECK_SECONDS)
