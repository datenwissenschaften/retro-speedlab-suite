import asyncio
from datetime import datetime
from pathlib import Path

import httpx
from atproto.exceptions import AtProtocolError
from loguru import logger
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..database import engine, utc_now
from ..lakehouse.outbox import publish
from .dimensions import LINK, MEDIA, TAG_SETS, TAGS, VIDEO
from .drafts import APPROVED, DAY, FAILED, PUBLISHED, PUBLISHING, PromotionDraft
from .event import WEEKLY
from .networks import bluesky
from .networks.posted import Posted
from .payloads import DRAFTS_TOPIC, draft_payload
from .picture import picture
from .settings import BLUESKY, PromotionSettings

NETWORK_ERRORS = (AtProtocolError, httpx.HTTPError, ValueError, OSError)


def published_today(session: Session, channel: str, now: datetime) -> int:
    counted = select(func.count(PromotionDraft.id)).where(
        PromotionDraft.channel == channel,
        PromotionDraft.kind != WEEKLY,
        PromotionDraft.status == PUBLISHED,
        PromotionDraft.published > now - DAY,
    )
    return session.scalars(counted).one()


async def bluesky_sent(settings: dict[str, str], session: Session, draft: PromotionDraft) -> Posted:
    copy = draft.copy
    if "dimensions" not in copy:
        raise ValueError(f"Draft {draft.id} predates the recorded post dimensions, so it is not published")
    tags, media = TAG_SETS[copy["dimensions"][TAGS]], copy["dimensions"][MEDIA]
    if media == VIDEO:
        if draft.media is None:
            raise ValueError(f"Draft {draft.id} is a video post without its video")
        return await asyncio.to_thread(
            bluesky.publish_video, settings, copy["text"], tags, draft.published_link, Path(draft.media)
        )
    if media == LINK:
        return await asyncio.to_thread(bluesky.publish, settings, copy["text"], tags, draft.published_link, None)
    shown = await picture(session, draft)
    return await asyncio.to_thread(bluesky.publish, settings, copy["text"], tags, shown.link, shown.image)


async def sent(settings: PromotionSettings, session: Session, draft: PromotionDraft) -> Posted:
    if draft.channel == BLUESKY:
        return await bluesky_sent(settings.channels[BLUESKY], session, draft)
    raise ValueError(f"Draft {draft.id} cannot go to {draft.channel}")


def failed(session: Session, draft: PromotionDraft, error: Exception) -> None:
    draft.status, draft.error = FAILED, repr(error)[:500]
    publish(session, DRAFTS_TOPIC, str(draft.id), draft_payload(draft))
    session.commit()
    logger.error(f"Promotion: draft {draft.id} was not published to {draft.channel}: {error!r}")


def claimed(session: Session, draft: PromotionDraft) -> bool:
    started = session.execute(
        update(PromotionDraft)
        .where(PromotionDraft.id == draft.id, PromotionDraft.status == APPROVED, PromotionDraft.post_id.is_(None))
        .values(status=PUBLISHING)
        .returning(PromotionDraft.id)
    ).first()
    session.commit()
    return started is not None


class Publisher:
    def __init__(self, settings: PromotionSettings) -> None:
        self.settings = settings

    async def publish(self, draft_id: int) -> None:
        with Session(engine) as session:
            draft = session.get_one(PromotionDraft, draft_id)
            try:
                if not claimed(session, draft):
                    return
                posted = await sent(self.settings, session, draft)
            except NETWORK_ERRORS as error:
                failed(session, draft, error)
                return
            draft.status, draft.post_id, draft.url, draft.published = PUBLISHED, posted.post_id, posted.url, utc_now()
            publish(session, DRAFTS_TOPIC, str(draft.id), draft_payload(draft))
            session.commit()
            logger.info(f"Promotion: draft {draft.id} is live on {draft.channel}: {posted.url}")
