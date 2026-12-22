from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import ForeignKey, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base
from .drafts import DAY

# the owner caps public posts at three a day per channel; 3 × 1,600 units stay under YouTube's 10,000-unit quota
DAILY_UPLOADS = 3
QUOTA_TIME = ZoneInfo("America/Los_Angeles")


class YoutubeUpload(Base):
    __tablename__ = "youtube_uploads"

    draft_id: Mapped[int] = mapped_column(ForeignKey("promotion_drafts.id"), primary_key=True)


def quota_day(now: datetime) -> datetime:
    return now.astimezone(QUOTA_TIME).replace(hour=0, minute=0, second=0, microsecond=0)


def next_quota_day(now: datetime) -> datetime:
    return (quota_day(now) + DAY).astimezone(UTC)


def cap_reached(session: Session, now: datetime) -> bool:
    since = quota_day(now).astimezone(UTC)
    today = select(func.count()).select_from(YoutubeUpload).where(YoutubeUpload.created >= since)
    return session.scalars(today).one() >= DAILY_UPLOADS
