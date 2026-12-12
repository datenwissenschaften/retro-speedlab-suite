from pydantic import BaseModel

from ..lakehouse.lake import VARIANT_SCORES, rows
from .assignment import seeded
from .settings import EngagementSettings

NO_SCORES = "no scores for this topic yet: post a new idea"
SERENDIPITY = "serendipity: post a new or random idea"
FOLLOWED = "followed the scores"


class NextVariant(BaseModel):
    campaign: str
    content: str | None
    reason: str


def next_variant(settings: EngagementSettings, campaign: str, unit: str) -> NextVariant:
    scores = sorted(
        (row for row in rows(VARIANT_SCORES) if row["campaign"] == campaign), key=lambda row: row["content"]
    )
    if not scores:
        return NextVariant(campaign=campaign, content=None, reason=NO_SCORES)
    draw = seeded("variant", campaign, unit)
    if draw.random() < settings.featured_floor:
        return NextVariant(campaign=campaign, content=None, reason=SERENDIPITY)
    chosen = draw.choices([row["content"] for row in scores], weights=[row["share"] for row in scores])[0]
    return NextVariant(campaign=campaign, content=chosen, reason=FOLLOWED)
