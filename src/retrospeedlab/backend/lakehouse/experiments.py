from datetime import datetime
from itertools import groupby

from pydantic import BaseModel

from .lake import LAB_EXPERIMENTS, Row, rows

METRIC_ORDER = ("frames_saved_per_hour", "crossing_rate", "record_hour_rate", "verify_failure_rate")
METRIC_FIELDS = (
    "metric",
    "better",
    "control_n",
    "treatment_n",
    "enough",
    "control_estimate",
    "treatment_estimate",
    "effect",
    "ci_lower",
    "ci_upper",
    "confidence",
    "p_value",
    "holm_p",
    "bh_p",
    "verdict",
)


class ExperimentMetric(BaseModel):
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
    holm_p: float | None
    bh_p: float | None
    verdict: str


class LabExperiment(BaseModel):
    game: str
    stamp: str
    changed_at: datetime
    computed_at: datetime
    metrics: list[ExperimentMetric]


def experiment(found: list[Row]) -> LabExperiment:
    ordered = sorted(found, key=lambda row: METRIC_ORDER.index(row["metric"]))
    metrics = [ExperimentMetric(**{field: row[field] for field in METRIC_FIELDS}) for row in ordered]
    first = found[0]
    return LabExperiment(
        game=first["game"],
        stamp=first["stamp"],
        changed_at=first["changed_at"],
        computed_at=first["computed_at"],
        metrics=metrics,
    )


def lab_experiments(game: str | None) -> list[LabExperiment]:
    found = [row for row in rows(LAB_EXPERIMENTS) if game is None or row["game"] == game]
    ordered = sorted(found, key=lambda row: (row["game"], row["stamp"]))
    grouped = [experiment(list(change)) for _, change in groupby(ordered, key=lambda row: (row["game"], row["stamp"]))]
    return sorted(grouped, key=lambda change: change.changed_at, reverse=True)
