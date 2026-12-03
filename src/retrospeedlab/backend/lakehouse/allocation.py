from datetime import datetime

from pydantic import BaseModel

from .lake import SEARCH_ALLOCATION, SEARCH_BANDIT, rows


class KindShare(BaseModel):
    role: str
    share: float
    best_probability: float
    saved: int
    improvements: int
    worker_seconds: float
    rate_mean: float
    rate_lower: float
    rate_upper: float


class SearchAllocation(BaseModel):
    game: str
    computed_at: datetime | None
    kinds: list[KindShare]


class BanditComparison(BaseModel):
    metric: str
    better: str
    control_n: int
    treatment_n: int
    enough: bool
    control_estimate: float | None
    treatment_estimate: float | None
    effect: float | None
    ci_lower: float | None
    ci_upper: float | None
    confidence: float | None
    p_value: float | None
    verdict: str
    computed_at: datetime


def search_allocation(game: str) -> SearchAllocation:
    found = sorted((row for row in rows(SEARCH_ALLOCATION) if row["game"] == game), key=lambda row: row["role"])
    kinds = [KindShare(**{field: row[field] for field in KindShare.model_fields}) for row in found]
    computed_at = min((row["computed_at"] for row in found), default=None)
    return SearchAllocation(game=game, computed_at=computed_at, kinds=kinds)


def bandit_comparison() -> BanditComparison | None:
    found = rows(SEARCH_BANDIT)
    if not found:
        return None
    return BanditComparison(**{field: found[0][field] for field in BanditComparison.model_fields})
