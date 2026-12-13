from datetime import datetime

from deltalake.exceptions import DeltaError
from loguru import logger

from ..lakehouse.lake import Row
from ..promotion.dimensions import DIMENSIONS, SEPARATOR
from ..promotion.event import PromotionEvent
from .assignment import period_of, seeded
from .featured import turn_weights
from .next_variant import next_variant
from .ranking import Mode, ranking, surface_rows
from .settings import EngagementSettings

PROMOTION = "promotion"
MIN_POSTS = 6
RETIRE_AFTER_POSTS = 8
LAKE_ERRORS = (DeltaError, OSError, KeyError, ValueError)


def draft_order(settings: EngagementSettings, events: list[PromotionEvent], now: datetime) -> list[PromotionEvent]:
    try:
        answer = ranking(settings, PROMOTION, period_of(now), now)
    except LAKE_ERRORS as error:
        logger.warning(f"Promotion: drafts keep their arrival order, the ranking is unavailable: {error!r}")
        return events
    if answer.mode is Mode.FIXED:
        return events
    position = {item.item: index for index, item in enumerate(answer.items)}
    ordered = sorted(events, key=lambda event: position[event.kind] if event.kind in position else len(position))
    logger.info(f"Promotion: {ordered[0].key} is drafted first ({answer.mode}: {answer.reason})")
    return ordered


def retired(found: list[Row], values: tuple[str, ...]) -> set[str]:
    measured = [row for row in found if row["item"] in values]
    if not measured:
        return set()
    best_lower = max(row["lower"] for row in measured)
    return {row["item"] for row in measured if row["exposures"] >= RETIRE_AFTER_POSTS and row["upper"] < best_lower}


def dimension_value(
    settings: EngagementSettings, channel: str, dimension: str, values: tuple[str, ...], unit: str, now: datetime
) -> str:
    surface = f"{channel}_{dimension}"
    chance = seeded("dimension", unit, surface)
    try:
        found = surface_rows(surface)
        answer = ranking(settings, surface, unit, now)
    except LAKE_ERRORS as error:
        logger.warning(f"Promotion: the {dimension} is drawn at random, the ranking is unavailable: {error!r}")
        return chance.choice(values)
    posts = sum(row["exposures"] for row in found if row["item"] in values)
    if posts < MIN_POSTS or answer.mode is Mode.FIXED:
        reason = f"only {posts:.1f} of {MIN_POSTS} measured posts yet" if posts < MIN_POSTS else answer.reason
        logger.info(f"Promotion: the {dimension} is drawn at random, {reason}")
        return chance.choice(values)
    kept = [value for value in values if value not in retired(found, values)]
    shares = {item.item: item.share for item in answer.items}
    weights = turn_weights(kept, shares, settings.featured_floor)
    chosen = chance.choices(kept, weights=weights)[0]
    chances = ", ".join(f"{value} {weight:.0%}" for value, weight in zip(kept, weights, strict=True))
    logger.info(f"Promotion: {dimension} {chosen} ({answer.mode}: {answer.reason}; chances {chances})")
    return chosen


def scored_dimensions(
    settings: EngagementSettings, campaign: str, choices: dict[str, tuple[str, ...]], now: datetime
) -> dict[str, str] | None:
    try:
        content = next_variant(settings, campaign, period_of(now)).content
    except LAKE_ERRORS as error:
        logger.warning(f"Promotion: the learner picks, the variant scores are unavailable: {error!r}")
        return None
    names = [name for name in DIMENSIONS if name in choices]
    values = [] if content is None else content.split(SEPARATOR)
    if len(values) != len(names) or any(value not in choices[name] for name, value in zip(names, values, strict=True)):
        return None
    logger.info(f"Promotion: {campaign} follows the scored variant {content}")
    return dict(zip(names, values, strict=True))


def draft_dimensions(
    settings: EngagementSettings,
    channel: str,
    campaign: str,
    choices: dict[str, tuple[str, ...]],
    unit: str,
    now: datetime,
) -> dict[str, str]:
    return scored_dimensions(settings, campaign, choices, now) or {
        dimension: dimension_value(settings, channel, dimension, values, unit, now)
        for dimension, values in choices.items()
    }
