import asyncio
from datetime import UTC, datetime
from pathlib import Path

import httpx
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..autonomy.switch import paused
from ..database import as_utc, engine, utc_now
from ..lakehouse.outbox import publish
from .drafts import APPROVED, PUBLISHED, PromotionDraft
from .networks import youtube
from .networks.posted import Posted
from .networks.youtube import HASHTAGS, SHORTS, QuotaExceeded, Video
from .payloads import DRAFTS_TOPIC, draft_payload
from .publisher import claimed, failed
from .quota import DAILY_UPLOADS, YoutubeUpload, cap_reached, next_quota_day
from .schedule import PUBLISH_CHECK_SECONDS, PromotionSchedule
from .settings import YOUTUBE, PromotionSettings

UPLOAD_ERRORS = (httpx.HTTPError, ValueError, KeyError, OSError)


def short_video(draft: PromotionDraft, publish_at: datetime | None) -> Video:
    copy = draft.copy
    return Video(
        f"{copy['title']} {SHORTS}", f"{copy['description']}\n\n{draft.published_link}\n\n{HASHTAGS}", publish_at
    )


def approved_shorts(session: Session) -> list[int]:
    approved = select(PromotionDraft.id).where(PromotionDraft.channel == YOUTUBE, PromotionDraft.status == APPROVED)
    return list(session.scalars(approved.order_by(PromotionDraft.id)))


def media_of(draft: PromotionDraft) -> Path:
    if draft.media is None:
        raise ValueError(f"Draft {draft.id} has no Short to upload")
    return Path(draft.media)


def went_up(session: Session, draft: PromotionDraft, posted: Posted, publish_at: datetime, now: datetime) -> None:
    draft.status, draft.post_id, draft.url = PUBLISHED, posted.post_id, posted.url
    draft.published = max(publish_at, now)
    session.add(YoutubeUpload(draft_id=draft.id))
    publish(session, DRAFTS_TOPIC, str(draft.id), draft_payload(draft))
    session.commit()
    logger.info(
        f"Promotion: draft {draft.id} is on YouTube, public from {draft.published:%Y-%m-%d %H:%M}: {posted.url}"
    )


class Uploader:
    def __init__(self, settings: PromotionSettings) -> None:
        self.settings = settings
        self.resumes = datetime.min.replace(tzinfo=UTC)

    async def upload_approved(self, now: datetime) -> None:
        if now < self.resumes:
            return
        with Session(engine) as session:
            if paused(session):
                return
            for draft_id in approved_shorts(session):
                if cap_reached(session, now):
                    logger.info(f"Promotion: {DAILY_UPLOADS} Shorts went up this quota day, the rest wait")
                    return
                if not await self.upload(session, session.get_one(PromotionDraft, draft_id), now):
                    return

    async def upload(self, session: Session, draft: PromotionDraft, now: datetime) -> bool:
        if not claimed(session, draft):
            return True
        publish_at = as_utc(session.get_one(PromotionSchedule, draft.id).publish_at)
        video = short_video(draft, publish_at if publish_at > now else None)
        try:
            posted = await asyncio.to_thread(youtube.upload, self.settings.channels[YOUTUBE], media_of(draft), video)
        except QuotaExceeded as error:
            self.wait_for_quota(session, draft, now, error)
            return False
        except UPLOAD_ERRORS as error:
            failed(session, draft, error)
            return True
        went_up(session, draft, posted, publish_at, now)
        return True

    def wait_for_quota(self, session: Session, draft: PromotionDraft, now: datetime, error: Exception) -> None:
        draft.status = APPROVED
        session.commit()
        self.resumes = next_quota_day(now)
        logger.warning(f"Promotion: {error}, draft {draft.id} waits until {self.resumes:%Y-%m-%d %H:%M} UTC")


async def upload_regularly(uploader: Uploader) -> None:
    while True:
        await uploader.upload_approved(utc_now())
        await asyncio.sleep(PUBLISH_CHECK_SECONDS)
