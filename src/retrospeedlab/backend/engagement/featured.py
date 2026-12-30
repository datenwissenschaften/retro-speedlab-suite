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
    serendipity: bool


def learned_weights(items: list[str], shares: dict[str, float]) -> list[float]:
    known = [shares[item] if item in shares else 0.0 for item in items]
    total = sum(known)
    return [share / total for share in known] if total > 0 else [1 / len(items)] * len(items)


def turn_weights(items: list[str], shares: dict[str, float], floor: float) -> list[float]:
    return [(1 - floor) * share + floor / len(items) for share in learned_weights(items, shares)]


def featured(settings: EngagementSettings, surface: str, items: list[str], unit: str, now: datetime) -> FeaturedAnswer:
    answer = ranking(settings, surface, unit, now)
    if answer.mode is Mode.FIXED:
        return FeaturedAnswer(mode=answer.mode, reason=answer.reason, featured=items[0], serendipity=False)
    shares = {item.item: item.share for item in answer.items}
    draw = seeded("featured", unit, *items)
    # the floor's draw comes first, so a pick knows whether the ranking or serendipity chose it
    serendipity = draw.random() < settings.featured_floor
    chosen = draw.choice(items) if serendipity else draw.choices(items, weights=learned_weights(items, shares))[0]
    weights = turn_weights(items, shares, settings.featured_floor)
    chances = ", ".join(f"{item} {weight:.0%}" for item, weight in zip(items, weights, strict=True))
    return FeaturedAnswer(
        mode=answer.mode, reason=f"{answer.reason}; chances {chances}", featured=chosen, serendipity=serendipity
    )
