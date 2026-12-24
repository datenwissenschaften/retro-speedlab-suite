from dataclasses import dataclass
from itertools import groupby
from math import sqrt
from statistics import fmean, stdev

from experimentation_toolkit import (
    AnalysisResult,
    Baseline,
    CorrectionMethod,
    DiagnosticStatus,
    Direction,
    MetricEvidence,
    SRMResult,
    analyze_continuous,
    analyze_proportion,
    check_sample_ratio_mismatch,
    judge_experiment,
)

from retrospeedlab.lake.experiments.analysis import ALPHA, benjamini_hochberg

AB = "ab"
HOLDOUT = "holdout"
# a player mutes music they dislike, so a higher mute rate is harm
FEWER_IS_BETTER = frozenset({"muted_rate"})


@dataclass(frozen=True, slots=True)
class Arms:
    experiment: str
    kind: str
    control: str
    treatment: str
    control_share: float


@dataclass(frozen=True, slots=True)
class Finding:
    arms: Arms
    metric: str
    primary: bool
    control_n: int
    treatment_n: int
    baseline: Baseline | None
    result: AnalysisResult | None
    srm: SRMResult | None


@dataclass(frozen=True, slots=True)
class Judged:
    finding: Finding
    holm_p: float | None
    bh_p: float | None
    verdict: str
    winner: str | None
    srm: SRMResult | None


def balanced(srm: SRMResult | None) -> bool:
    return srm is None or srm.status is DiagnosticStatus.PASS


def sample_ratio(arms: Arms, control_n: int, treatment_n: int) -> SRMResult | None:
    if control_n + treatment_n == 0:
        return None
    return check_sample_ratio_mismatch(
        observed_counts={arms.control: control_n, arms.treatment: treatment_n},
        expected_proportions={arms.control: arms.control_share, arms.treatment: 1.0 - arms.control_share},
    )


def rate_baseline(hits: int, total: int) -> Baseline | None:
    if total == 0:
        return None
    rate = hits / total
    return Baseline(mean=rate, standard_deviation=sqrt(rate * (1.0 - rate)))


def rate_finding(
    arms: Arms, metric: str, primary: bool, control: tuple[int, int], treatment: tuple[int, int], minimum: int
) -> Finding:
    (control_hits, control_n), (treatment_hits, treatment_n) = control, treatment
    srm = sample_ratio(arms, control_n, treatment_n)
    baseline = rate_baseline(control_hits + treatment_hits, control_n + treatment_n)
    if min(control_n, treatment_n) < minimum:
        return Finding(arms, metric, primary, control_n, treatment_n, baseline, None, srm)
    result = analyze_proportion(
        control_successes=control_hits,
        control_total=control_n,
        treatment_successes=treatment_hits,
        treatment_total=treatment_n,
        metric_name=metric,
    )
    return Finding(arms, metric, primary, control_n, treatment_n, baseline, result, srm)


def mean_finding(
    arms: Arms, metric: str, primary: bool, control: list[float], treatment: list[float], minimum: int
) -> Finding:
    srm = sample_ratio(arms, len(control), len(treatment))
    values = [*control, *treatment]
    baseline = Baseline(mean=fmean(values), standard_deviation=stdev(values)) if len(values) > 1 else None
    if min(len(control), len(treatment)) < minimum:
        return Finding(arms, metric, primary, len(control), len(treatment), baseline, None, srm)
    result = analyze_continuous(control=control, treatment=treatment, metric_name=metric)
    return Finding(arms, metric, primary, len(control), len(treatment), baseline, result, srm)


def evidence(finding: Finding) -> MetricEvidence:
    better = Direction.LOWER if finding.metric in FEWER_IS_BETTER else Direction.HIGHER
    return MetricEvidence(name=finding.metric, better=better, primary=finding.primary, result=finding.result)


def judged_experiment(findings: list[Finding]) -> list[Judged]:
    arms = findings[0].arms
    # the primary metric counts the assigned units, so its split is the experiment's sample ratio
    srm = next(finding for finding in findings if finding.primary).srm
    judged = judge_experiment(
        experiment=arms.experiment,
        control=arms.control,
        treatment=arms.treatment,
        metrics=[evidence(finding) for finding in findings],
        srm=srm,
        correction=CorrectionMethod.HOLM,
        alpha=ALPHA,
    )
    bh = benjamini_hochberg(judged)
    winner = judged.winner if arms.kind == AB else None
    return [
        Judged(
            finding,
            found.adjusted_p_value,
            bh[finding.metric] if finding.metric in bh else None,
            found.verdict.value,
            winner if finding.primary else None,
            srm,
        )
        for finding, found in zip(findings, judged.metrics, strict=True)
    ]


def judged_all(findings: list[Finding]) -> list[Judged]:
    ordered = sorted(findings, key=lambda finding: finding.arms.experiment)
    return [
        judged
        for _, group in groupby(ordered, key=lambda finding: finding.arms.experiment)
        for judged in judged_experiment(list(group))
    ]
