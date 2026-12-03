import asyncio
from datetime import datetime, timedelta
from typing import Any

from loguru import logger
from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base, engine, utc_now
from ..lakehouse.outbox import publish
from .drafts import PUBLISHED, PromotionDraft
from .networks import bluesky, youtube
from .networks.posted import Performance
from .payloads import METRICS_TOPIC
from .publisher import NETWORK_ERRORS
from .settings import BLUESKY, YOUTUBE, PromotionSettings

MEASURED_FOR = timedelta(days=30)
MEASURE_EVERY_SECONDS = 6 * 3600
READERS = {BLUESKY: bluesky.performance, YOUTUBE: youtube.performance}


class PromotionMetric(Base):
    __tablename__ = "promotion_metrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    draft_id: Mapped[int] = mapped_column(ForeignKey("promotion_drafts.id"), index=True)
    channel: Mapped[str] = mapped_column(String(20))
    variant: Mapped[int] = mapped_column(Integer)
    views: Mapped[int | None] = mapped_column(Integer)
    likes: Mapped[int] = mapped_column(Integer)
    reposts: Mapped[int | None] = mapped_column(Integer)
    replies: Mapped[int | None] = mapped_column(Integer)
    average_view_seconds: Mapped[float | None] = mapped_column(Float)
    subscribers_gained: Mapped[int | None] = mapped_column(Integer)
    copy: Mapped[dict[str, Any]] = mapped_column(JSON)
    measured: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


def measured_drafts(session: Session, now: datetime) -> list[PromotionDraft]:
    recent = select(PromotionDraft).where(
        PromotionDraft.status == PUBLISHED, PromotionDraft.published > now - MEASURED_FOR
    )
    return list(session.scalars(recent))


def metric(draft: PromotionDraft, performance: Performance) -> PromotionMetric:
    return PromotionMetric(
        draft_id=draft.id,
        channel=draft.channel,
        variant=draft.variant,
        views=performance.views,
        likes=performance.likes,
        reposts=performance.reposts,
        replies=performance.replies,
        average_view_seconds=performance.average_view_seconds,
        subscribers_gained=performance.subscribers_gained,
        copy=draft.copy,
    )


def metric_payload(row: PromotionMetric, draft: PromotionDraft) -> dict[str, Any]:
    return {
        "draft_id": row.draft_id,
        "event": draft.event,
        "kind": draft.kind,
        "game": draft.game,
        "channel": row.channel,
        "variant": row.variant,
        "copy": row.copy,
        "views": row.views,
        "likes": row.likes,
        "reposts": row.reposts,
        "replies": row.replies,
        "average_view_seconds": row.average_view_seconds,
        "subscribers_gained": row.subscribers_gained,
        "measured": row.measured.isoformat(),
    }


async def measure(settings: PromotionSettings) -> None:
    with Session(engine) as session:
        for draft in measured_drafts(session, utc_now()):
            if draft.post_id is None or draft.channel not in settings.channels:
                continue
            reader = READERS[draft.channel]
            try:
                performance = await asyncio.to_thread(reader, settings.channels[draft.channel], draft.post_id)
            except NETWORK_ERRORS as error:
                logger.warning(f"Promotion: draft {draft.id} on {draft.channel} was not measured: {error!r}")
                continue
            row = metric(draft, performance)
            session.add(row)
            session.flush()
            publish(session, METRICS_TOPIC, str(draft.id), metric_payload(row, draft))
            session.commit()


async def measure_regularly(settings: PromotionSettings) -> None:
    while True:
        await measure(settings)
        await asyncio.sleep(MEASURE_EVERY_SECONDS)
