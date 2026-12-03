from collections.abc import Callable
from dataclasses import dataclass

from experimentation_toolkit import (
    AnalysisResult,
    CorrectionMethod,
    Direction,
    ExperimentVerdict,
    MetricEvidence,
    adjust_p_values,
    analyze_continuous,
    analyze_proportion,
    judge_experiment,
)

from retrospeedlab.lake.experiments.arms import Arm

ALPHA = 0.05
MIN_HOURS = 12
MIN_TRIALS = 30
FRAMES_SAVED = "frames_saved_per_hour"
DEPLOY = "deploy"
BEFORE = "before"
AFTER = "after"


@dataclass(frozen=True, slots=True)
class Metric:
    name: str
    better: Direction
    samples: Callable[[Arm], int]
    minimum: int
    analyze: Callable[[Arm, Arm], AnalysisResult]


@dataclass(frozen=True, slots=True)
class Outcome:
    metric: Metric
    control_n: int
    treatment_n: int
    result: AnalysisResult | None
    holm_p: float | None
    bh_p: float | None
    verdict: str


def frames_saved(before: Arm, after: Arm) -> AnalysisResult:
    return analyze_continuous(control=before.saved, treatment=after.saved, metric_name=FRAMES_SAVED)


def crossing_rate(before: Arm, after: Arm) -> AnalysisResult:
    return analyze_proportion(
        control_successes=before.crossings,
        control_total=before.attempts,
        treatment_successes=after.crossings,
        treatment_total=after.attempts,
        metric_name="crossing_rate",
    )


def record_rate(before: Arm, after: Arm) -> AnalysisResult:
    return analyze_proportion(
        control_successes=before.record_hours,
        control_total=len(before.hours),
        treatment_successes=after.record_hours,
        treatment_total=len(after.hours),
        metric_name="record_hour_rate",
    )


def verify_failures(before: Arm, after: Arm) -> AnalysisResult:
    return analyze_proportion(
        control_successes=before.unverified,
        control_total=before.verified,
        treatment_successes=after.unverified,
        treatment_total=after.verified,
        metric_name="verify_failure_rate",
    )


METRICS = (
    Metric(FRAMES_SAVED, Direction.HIGHER, lambda arm: len(arm.hours), MIN_HOURS, frames_saved),
    Metric("crossing_rate", Direction.HIGHER, lambda arm: arm.attempts, MIN_TRIALS, crossing_rate),
    Metric("record_hour_rate", Direction.HIGHER, lambda arm: len(arm.hours), MIN_HOURS, record_rate),
    Metric("verify_failure_rate", Direction.LOWER, lambda arm: arm.verified, MIN_TRIALS, verify_failures),
)


def enough(metric: Metric, before: Arm, after: Arm) -> bool:
    searched = min(len(before.hours), len(after.hours)) >= MIN_HOURS
    return searched and metric.samples(before) >= metric.minimum and metric.samples(after) >= metric.minimum


# the Holm-adjusted p-values decide; the Benjamini-Hochberg ones are shown beside them
def benjamini_hochberg(judged: ExperimentVerdict) -> dict[str, float]:
    tested = {
        metric.metric: metric.result.p_value
        for metric in judged.metrics
        if metric.result is not None and metric.result.p_value is not None
    }
    if not tested:
        return {}
    corrected = adjust_p_values(
        list(tested.values()),
        method=CorrectionMethod.BENJAMINI_HOCHBERG,
        alpha=judged.alpha,
        hypothesis_labels=list(tested),
    )
    return dict(zip(tested, corrected.adjusted_p_values, strict=True))


def evidence(metric: Metric, before: Arm, after: Arm) -> MetricEvidence:
    result = metric.analyze(before, after) if enough(metric, before, after) else None
    return MetricEvidence(name=metric.name, better=metric.better, primary=metric.name == FRAMES_SAVED, result=result)


def analyzed(before: Arm, after: Arm) -> list[Outcome]:
    judged = judge_experiment(
        experiment=DEPLOY,
        control=BEFORE,
        treatment=AFTER,
        metrics=[evidence(metric, before, after) for metric in METRICS],
        srm=None,
        correction=CorrectionMethod.HOLM,
        alpha=ALPHA,
    )
    bh = benjamini_hochberg(judged)
    return [
        Outcome(
            metric,
            metric.samples(before),
            metric.samples(after),
            found.result,
            found.adjusted_p_value,
            bh[metric.name] if metric.name in bh else None,
            found.verdict.value,
        )
        for metric, found in zip(METRICS, judged.metrics, strict=True)
    ]


def primary(outcomes: list[Outcome]) -> Outcome:
    return next(outcome for outcome in outcomes if outcome.metric.name == FRAMES_SAVED)
