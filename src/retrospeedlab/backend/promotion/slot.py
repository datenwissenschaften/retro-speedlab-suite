from collections import defaultdict
from datetime import datetime, timedelta
from itertools import count
from statistics import fmean

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import as_utc
from .drafts import DAILY_POSTS, DAY, PUBLISHED, PromotionDraft
from .metrics import PromotionMetric
from .schedule import PromotionSchedule, Slot, free, taken
from .settings import YOUTUBE

DEFAULT_HOURS = (16, 19)
DEFAULT_REASON = "default hours for a global gaming audience, 18:00 and 21:00 SAST, until enough Shorts are measured"
MIN_SHORTS_PER_HOUR = 2
UPLOAD_LEAD = timedelta(hours=1)
MIN_GAP = timedelta(hours=3)


def views_by_hour(session: Session) -> dict[int, list[int]]:
    measured = session.execute(
        select(PromotionDraft.id, PromotionDraft.published, PromotionMetric.views)
        .join(PromotionMetric, PromotionMetric.draft_id == PromotionDraft.id)
        .where(
            PromotionDraft.channel == YOUTUBE, PromotionDraft.status == PUBLISHED, PromotionMetric.views.is_not(None)
        )
        .order_by(PromotionMetric.measured)
    )
    latest = {draft_id: (as_utc(published).hour, views) for draft_id, published, views in measured}
    by_hour: dict[int, list[int]] = defaultdict(list)
    for hour, views in latest.values():
        by_hour[hour].append(views)
    return by_hour


def best_hours(session: Session) -> tuple[tuple[int, ...], str]:
    by_hour = {hour: views for hour, views in views_by_hour(session).items() if len(views) >= MIN_SHORTS_PER_HOUR}
    if len(by_hour) < DAILY_POSTS:
        return DEFAULT_HOURS, DEFAULT_REASON
    best = sorted(by_hour, key=lambda hour: fmean(by_hour[hour]), reverse=True)[:DAILY_POSTS]
    return (
        tuple(sorted(best)),
        f"the hours with the most views per Short, from {sum(map(len, by_hour.values()))} Shorts",
    )


def fits(slot: datetime, occupied: list[datetime]) -> bool:
    return free(slot, occupied) and all(abs(slot - moment) >= MIN_GAP for moment in occupied)


def suggest_slot(session: Session, draft: PromotionDraft, now: datetime) -> Slot:
    hours, reason = best_hours(session)
    occupied = taken(session, draft, now)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    candidates = (midnight + DAY * days + timedelta(hours=hour) for days in count() for hour in hours)
    at = next(
        slot
        for slot in candidates
        if slot >= now + UPLOAD_LEAD
        and free(slot, occupied)
        and all(abs(slot - moment) >= MIN_GAP for moment in occupied)
    )
    session.merge(PromotionSchedule(draft_id=draft.id, publish_at=at))
    session.commit()
    return Slot(at, reason)
