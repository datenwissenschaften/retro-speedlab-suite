from datetime import datetime, timedelta
from enum import StrEnum

from experimentation_toolkit import in_holdout
from pydantic import BaseModel

from retrospeedlab.experiments import HOLDOUT_SHARE

from ..lakehouse.lake import CONTENT_RANKING, Row, rows
from .assignment import seeded
from .settings import EngagementSettings

LEARNED = "learned order"
RANDOM = "holdout: random order"
SWITCHED_OFF = "switched off"
NO_RANKING = "no ranking yet"


class Mode(StrEnum):
    FIXED = "fixed"
    ADAPTIVE = "adaptive"
    HOLDOUT = "holdout"


class RankedItem(BaseModel):
    item: str
    share: float


class RankingAnswer(BaseModel):
    surface: str
    mode: Mode
    reason: str
    items: list[RankedItem]


def fixed(surface: str, reason: str) -> RankingAnswer:
    return RankingAnswer(surface=surface, mode=Mode.FIXED, reason=reason, items=[])


def surface_rows(surface: str) -> list[Row]:
    return sorted(
        (row for row in rows(CONTENT_RANKING) if row["surface"] == surface), key=lambda row: row["sampled_rank"]
    )


def stale(found: list[Row], settings: EngagementSettings, now: datetime) -> datetime | None:
    computed_at = min(row["computed_at"] for row in found)
    return computed_at if now - computed_at > timedelta(hours=settings.stale_hours) else None


def holdout(surface: str, unit: str, items: list[str]) -> RankingAnswer:
    shuffled = list(items)
    seeded("order", surface, unit).shuffle(shuffled)
    share = 1 / len(shuffled)
    ranked = [RankedItem(item=item, share=share) for item in shuffled]
    return RankingAnswer(surface=surface, mode=Mode.HOLDOUT, reason=RANDOM, items=ranked)


def ranking(settings: EngagementSettings, surface: str, unit: str, now: datetime) -> RankingAnswer:
    if not settings.on(settings.surfaces[surface].switch):
        return fixed(surface, SWITCHED_OFF)
    found = surface_rows(surface)
    if not found:
        return fixed(surface, NO_RANKING)
    computed_at = stale(found, settings, now)
    if computed_at is not None:
        return fixed(surface, f"the ranking of {computed_at:%Y-%m-%d %H:%M} UTC is stale")
    if in_holdout(surface=surface, unit=unit, share=HOLDOUT_SHARE):
        return holdout(surface, unit, [row["item"] for row in found])
    ranked = [RankedItem(item=row["item"], share=row["share"]) for row in found]
    return RankingAnswer(surface=surface, mode=Mode.ADAPTIVE, reason=LEARNED, items=ranked)
