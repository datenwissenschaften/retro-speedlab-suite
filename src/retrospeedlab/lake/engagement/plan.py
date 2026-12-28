import json
from dataclasses import replace
from datetime import datetime

from experimentation_toolkit import (
    CandidateMetric,
    ExperimentCandidate,
    MetricSizing,
    MetricType,
    PlanAssumptions,
    PlannedExperiment,
    PortfolioPlan,
    PrimaryMetric,
    choose_primary_metric,
    plan_portfolio,
)
from pyspark.sql.types import DoubleType, LongType, StringType, StructField, StructType, TimestampType

from retrospeedlab.experiments import EXPERIMENTS, MUSIC_GOALS, Experiment
from retrospeedlab.lake.engagement.analysis import AB, Finding, Judged, balanced
from retrospeedlab.lake.experiments.analysis import ALPHA
from retrospeedlab.lake.settings import DAYS_PER_WEEK, EngagementSettings

VISIT = "visit"
SURFACES = {VISIT: "site", "time": "stream"}
MUSIC = "music"
METRIC_TYPES = {VISIT: MetricType.PROPORTION, "time": MetricType.CONTINUOUS}
ARMS = 2
PLAN = StructType(
    [
        StructField("experiment", StringType(), False),
        StructField("surface", StringType(), False),
        StructField("status", StringType(), False),
        StructField("metric", StringType(), False),
        StructField("metric_since", TimestampType(), False),
        StructField("metric_estimates", StringType(), False),
        StructField("exposures_per_week", DoubleType(), False),
        StructField("gathered_per_arm", LongType(), False),
        StructField("needed_per_arm", LongType(), True),
        StructField("weeks_to_decision", DoubleType(), True),
        StructField("alpha", DoubleType(), False),
        StructField("computed_at", TimestampType(), False),
    ]
)


def assumptions(settings: EngagementSettings) -> PlanAssumptions:
    plan = settings.plan
    return PlanAssumptions(
        alpha=ALPHA,
        power=plan.power,
        minimum_effect=plan.minimum_effect,
        horizon_weeks=plan.horizon_weeks,
        window_weeks=settings.window_days / DAYS_PER_WEEK,
        switch_speedup=plan.switch_speedup,
    )


def surface(experiment: Experiment) -> str:
    # a music round counts game plays, traffic of its own, so it never queues behind the site's tests
    return MUSIC if experiment.goals == MUSIC_GOALS else SURFACES[experiment.scope]


def minimum(scope: str, settings: EngagementSettings) -> int:
    return settings.min_exposures if scope == VISIT else settings.min_blocks


def candidate(
    name: str, group: list[Finding], primary: PrimaryMetric | None, winner: str | None, settings: EngagementSettings
) -> ExperimentCandidate:
    experiment = EXPERIMENTS[name]
    # a metric missing in some blocks has fewer samples, so the experiment's traffic is its largest count
    widest = max(group, key=lambda finding: finding.control_n + finding.treatment_n)
    weeks = settings.window_days / DAYS_PER_WEEK
    return ExperimentCandidate(
        name=name,
        surface=surface(experiment),
        exposures_per_arm_per_week=(widest.control_n + widest.treatment_n) / ARMS / weeks,
        gathered_per_arm=min(widest.control_n, widest.treatment_n),
        minimum_per_arm=minimum(experiment.scope, settings),
        metrics=tuple(
            CandidateMetric(name=finding.metric, metric_type=METRIC_TYPES[experiment.scope], baseline=finding.baseline)
            for finding in group
        ),
        primary=primary,
        winner=winner,
    )


def decisive(findings: list[Finding], name: str) -> list[Finding]:
    # a site test decides on its first goal, a stream test on whichever metric decides soonest
    visit = EXPERIMENTS[name].scope == VISIT
    tested = [item for item in findings if item.arms.kind == AB and item.arms.experiment == name]
    return [item for item in tested if not visit or item.primary]


def choices(
    findings: list[Finding], previous: dict[str, PrimaryMetric], settings: EngagementSettings, now: datetime
) -> dict[str, PrimaryMetric]:
    return {
        name: choose_primary_metric(
            candidate(name, decisive(findings, name), previous[name] if name in previous else None, None, settings),
            assumptions=assumptions(settings),
            now=now,
        )
        for name in EXPERIMENTS
    }


def with_primaries(findings: list[Finding], chosen: dict[str, PrimaryMetric]) -> list[Finding]:
    return [
        replace(finding, primary=finding.metric == chosen[finding.arms.experiment].metric)
        if finding.arms.kind == AB
        else finding
        for finding in findings
    ]


def estimates_json(sizings: tuple[MetricSizing, ...]) -> str:
    return json.dumps(
        {
            sizing.metric: {"needed_per_arm": sizing.needed_per_arm, "weeks_of_data": sizing.weeks_of_data}
            for sizing in sizings
        }
    )


def plan_row(planned: PlannedExperiment, now: datetime) -> tuple[object, ...]:
    return (
        planned.name,
        planned.surface,
        planned.status.value,
        planned.primary.metric,
        planned.primary.since,
        estimates_json(planned.sizings),
        planned.exposures_per_week,
        planned.gathered_per_arm,
        planned.needed_per_arm,
        planned.weeks_to_decision,
        planned.alpha,
        now,
    )


def portfolio(
    judged: list[Judged],
    chosen: dict[str, PrimaryMetric],
    shipped: dict[str, str],
    settings: EngagementSettings,
    now: datetime,
) -> PortfolioPlan:
    findings = [item.finding for item in judged]
    # a shipped test gathers no more blocks, so it never holds the surface even when its old blocks stay undecided
    winners = shipped | {
        item.finding.arms.experiment: item.winner for item in judged if item.finding.primary and item.winner is not None
    }
    candidates = [
        candidate(name, decisive(findings, name), chosen[name], winners[name] if name in winners else None, settings)
        for name in EXPERIMENTS
    ]
    return plan_portfolio(candidates, assumptions=assumptions(settings), now=now)


def powered(planned: PlannedExperiment) -> bool:
    return planned.needed_per_arm is not None and planned.gathered_per_arm >= planned.needed_per_arm


def settled(
    judged: list[Judged],
    chosen: dict[str, PrimaryMetric],
    shipped: dict[str, str],
    settings: EngagementSettings,
    now: datetime,
) -> list[Judged]:
    # a balanced test that gathered its sample without a clear change keeps its control, so it finishes
    planned = portfolio(judged, chosen, shipped, settings, now).experiments
    done = {item.name for item in planned if powered(item)}
    return [
        replace(item, winner=item.finding.arms.control)
        if item.finding.primary
        and item.finding.arms.kind == AB
        and item.finding.arms.experiment in done
        and item.finding.result is not None
        and item.winner is None
        and balanced(item.srm)
        else item
        for item in judged
    ]


def plan_rows(
    judged: list[Judged],
    chosen: dict[str, PrimaryMetric],
    shipped: dict[str, str],
    settings: EngagementSettings,
    now: datetime,
) -> list[tuple[object, ...]]:
    return [plan_row(planned, now) for planned in portfolio(judged, chosen, shipped, settings, now).experiments]
