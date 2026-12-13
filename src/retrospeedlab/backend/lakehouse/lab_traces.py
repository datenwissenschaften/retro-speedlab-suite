from datetime import date, datetime

from pydantic import BaseModel

from ..promotion.settings import BLUESKY
from .lake import CONTENT_RANKING, LAB_RUN_TRACES, LAB_TRACE_DAILY, PROMOTION_ROI, Row, models, rows

DIMENSION_SURFACE = f"{BLUESKY}_"


class LabTraceDay(BaseModel):
    date: date
    game: str
    runs: int
    rounds: int
    minutes: float
    cost_usd: float
    tokens: int
    input_tokens: int
    output_tokens: int
    tool_calls: int


class LabTraceRun(BaseModel):
    game: str
    stamp: str
    outcome: str
    started_at: datetime
    rounds: int
    minutes: float
    model: str | None
    cost_usd: float
    turns: int
    tool_calls: int
    tool_errors: int
    tokens: int
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int


class LabTraces(BaseModel):
    days: list[LabTraceDay]
    runs: list[LabTraceRun]


class PromotionVariant(BaseModel):
    channel: str
    kind: str
    variant: int
    drafts: int
    cost_usd: float
    views: int | None
    likes: int
    follows: int | None
    views_per_dollar: float | None
    views_lower: float | None
    views_upper: float | None
    likes_per_dollar: float | None
    likes_lower: float | None
    likes_upper: float | None
    computed_at: datetime


class PromotionDimension(BaseModel):
    dimension: str
    value: str
    posts: float
    engagement: float
    per_post: float
    lower: float
    upper: float
    share: float
    computed_at: datetime


def dimension(row: Row) -> PromotionDimension:
    return PromotionDimension(
        dimension=row["surface"].removeprefix(DIMENSION_SURFACE),
        value=row["item"],
        posts=row["exposures"],
        engagement=row["outcomes"],
        per_post=row["mean"],
        lower=row["lower"],
        upper=row["upper"],
        share=row["share"],
        computed_at=row["computed_at"],
    )


def lab_traces() -> LabTraces:
    days = sorted(models(LabTraceDay, rows(LAB_TRACE_DAILY)), key=lambda day: (day.date, day.game))
    runs = sorted(models(LabTraceRun, rows(LAB_RUN_TRACES)), key=lambda run: run.started_at, reverse=True)
    return LabTraces(days=days, runs=runs)


def promotion_variants() -> list[PromotionVariant]:
    return sorted(
        models(PromotionVariant, rows(PROMOTION_ROI)), key=lambda found: (found.channel, found.kind, found.variant)
    )


def promotion_dimensions() -> list[PromotionDimension]:
    found = [dimension(row) for row in rows(CONTENT_RANKING) if row["surface"].startswith(DIMENSION_SURFACE)]
    return sorted(found, key=lambda shown: (shown.dimension, -shown.per_post))
