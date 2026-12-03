from collections import defaultdict
from dataclasses import dataclass
from random import Random
from statistics import fmean

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import as_utc
from .drafts import DAY, PUBLISHED, PromotionDraft
from .metrics import PromotionMetric

SERENDIPITY = 0.2
HOURS = range(24)
CHANCE = Random()


@dataclass(frozen=True, slots=True)
class BestHour:
    hour: int
    posts: int
    measured: bool


def engagement(metric: PromotionMetric) -> int:
    return sum(count for count in (metric.likes, metric.reposts, metric.replies) if count is not None)


def first_day_engagement(session: Session, channel: str) -> dict[int, list[int]]:
    measured = session.execute(
        select(PromotionDraft.id, PromotionDraft.published, PromotionMetric)
        .join(PromotionMetric, PromotionMetric.draft_id == PromotionDraft.id)
        .where(PromotionDraft.channel == channel, PromotionDraft.status == PUBLISHED)
        .order_by(PromotionMetric.measured)
    )
    first: dict[int, tuple[int, int]] = {}
    for draft_id, published, metric in measured:
        if draft_id not in first and as_utc(metric.measured) - as_utc(published) >= DAY:
            first[draft_id] = (as_utc(published).hour, engagement(metric))
    by_hour: dict[int, list[int]] = defaultdict(list)
    for hour, engaged in first.values():
        by_hour[hour].append(engaged)
    return by_hour


def best_hour(session: Session, channel: str) -> BestHour | None:
    by_hour = first_day_engagement(session, channel)
    if not by_hour:
        return None
    posts = sum(len(engaged) for engaged in by_hour.values())
    if CHANCE.random() < SERENDIPITY:
        return BestHour(CHANCE.choice(least_tried(by_hour)), posts, False)
    return BestHour(max(by_hour, key=lambda hour: fmean(by_hour[hour])), posts, True)


def least_tried(by_hour: dict[int, list[int]]) -> list[int]:
    tried = {hour: len(by_hour[hour]) if hour in by_hour else 0 for hour in HOURS}
    fewest = min(tried.values())
    return [hour for hour, count in tried.items() if count == fewest]
