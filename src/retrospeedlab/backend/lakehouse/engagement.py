from datetime import datetime

from pydantic import BaseModel

from ..engagement.settings import EngagementSettings
from .lake import ENGAGEMENT_EXPERIMENTS, EXPERIMENT_PLAN, models, rows

HOLDOUT = "holdout"
GATHERING = "gathering data"


class EngagementExperiment(BaseModel):
    experiment: str
    kind: str
    metric: str
    control: str
    treatment: str
    control_n: int
    treatment_n: int
    control_estimate: float | None
    treatment_estimate: float | None
    effect: float | None
    ci_lower: float | None
    ci_upper: float | None
    confidence: float | None
    holm_p: float | None
    srm_ok: bool
    verdict: str


class PlannedExperiment(BaseModel):
    experiment: str
    surface: str
    status: str
    metric: str
    metric_since: datetime
    exposures_per_week: float
    gathered_per_arm: int
    needed_per_arm: int | None
    weeks_to_decision: float | None


class EngagementOverview(BaseModel):
    switches: dict[str, bool]
    experiments: list[EngagementExperiment]
    plan: list[PlannedExperiment]
    computed_at: datetime | None


def engagement_overview(settings: EngagementSettings) -> EngagementOverview:
    found = rows(ENGAGEMENT_EXPERIMENTS)
    listed = (row for row in found if row["enough"] or row["kind"] == HOLDOUT)
    shown = sorted(listed, key=lambda row: (row["experiment"], row["metric"]))
    experiments = [
        EngagementExperiment(
            **{field: row[field] for field in EngagementExperiment.model_fields if field != "verdict"},
            verdict=row["verdict"] if row["enough"] else GATHERING,
        )
        for row in shown
    ]
    plan = sorted(
        models(PlannedExperiment, rows(EXPERIMENT_PLAN)), key=lambda item: (item.surface, -item.exposures_per_week)
    )
    computed_at = max((row["computed_at"] for row in found), default=None)
    return EngagementOverview(
        switches=settings.switches.model_dump(), experiments=experiments, plan=plan, computed_at=computed_at
    )
