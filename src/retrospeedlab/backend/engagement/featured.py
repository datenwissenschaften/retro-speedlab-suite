from datetime import datetime

from pydantic import BaseModel

from .assignment import seeded
from .ranking import Mode, ranking
from .settings import EngagementSettings

STREAM_GAMES = "stream_games"


class FeaturedAnswer(BaseModel):
    mode: Mode
    reason: str
    featured: str


def turn_weights(items: list[str], shares: dict[str, float], floor: float) -> list[float]:
    known = [shares[item] if item in shares else 0.0 for item in items]
    total = sum(known)
    learned = [share / total for share in known] if total > 0 else [1 / len(items)] * len(items)
    return [(1 - floor) * share + floor / len(items) for share in learned]


def featured(settings: EngagementSettings, surface: str, items: list[str], unit: str, now: datetime) -> FeaturedAnswer:
    answer = ranking(settings, surface, unit, now)
    if answer.mode is Mode.FIXED:
        return FeaturedAnswer(mode=answer.mode, reason=answer.reason, featured=items[0])
    shares = {item.item: item.share for item in answer.items}
    weights = turn_weights(items, shares, settings.featured_floor)
    chosen = seeded("featured", unit, *items).choices(items, weights=weights)[0]
    chances = ", ".join(f"{item} {weight:.0%}" for item, weight in zip(items, weights, strict=True))
    return FeaturedAnswer(mode=answer.mode, reason=f"{answer.reason}; chances {chances}", featured=chosen)
