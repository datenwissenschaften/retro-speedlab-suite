from collections.abc import Callable
from datetime import datetime

from retrospeedlab.docs_site.cells import CLEAR, Cell, Table, Tile, bar, number, pill, text
from retrospeedlab.docs_site.labels import (
    NOT_YET,
    PERCENT,
    age_label,
    count_label,
    fixed,
    game_title,
    rounded,
    share_label,
    tenths,
)
from retrospeedlab.docs_site.lake import source_name
from retrospeedlab.docs_site.payloads import (
    EngagementExperiment,
    EstimatedMetric,
    LabExperiment,
    PromotionDimension,
    PromotionVariant,
)

MIN_HOURS = 12
P_DIGITS = 3
METRICS = {
    "frames_saved_per_hour": "Frames saved per searched hour",
    "crossing_rate": "Attempts that crossed into a new state",
    "record_hour_rate": "Searched hours with a new record",
    "verify_failure_rate": "Won runs that did not replay",
}
RATES = frozenset({"crossing_rate", "record_hour_rate", "verify_failure_rate"})
DIMENSIONS = {"cta": "call to action", "tags": "hashtags"}


def metric_name(metric: str) -> str:
    return METRICS[metric] if metric in METRICS else metric


def shown(metric: str, value: float) -> str:
    return f"{fixed(value * PERCENT, 1)}%" if metric in RATES else fixed(value, 1)


def signed(metric: str, value: float) -> str:
    return f"{'+' if value > 0 else ''}{shown(metric, value)}"


def estimate_label(metric: EstimatedMetric) -> str:
    if metric.control_estimate is None or metric.treatment_estimate is None:
        return NOT_YET
    return f"{shown(metric.metric, metric.control_estimate)} → {shown(metric.metric, metric.treatment_estimate)}"


def interval_label(metric: EstimatedMetric) -> str:
    if metric.ci_lower is None or metric.ci_upper is None or metric.confidence is None:
        return NOT_YET
    interval = f"{signed(metric.metric, metric.ci_lower)} to {signed(metric.metric, metric.ci_upper)}"
    return f"{rounded(metric.confidence * PERCENT)}% interval {interval}"


def p_label(value: float | None) -> str:
    return NOT_YET if value is None else fixed(value, P_DIGITS)


def dimension_name(dimension: str) -> str:
    return DIMENSIONS[dimension] if dimension in DIMENSIONS else dimension


def experiment_rows(experiment: LabExperiment, titles: dict[str, str], now: datetime) -> list[list[Cell]]:
    run: list[Cell] = [game_title(titles, experiment.game), age_label(experiment.changed_at, now)]
    if not any(metric.enough for metric in experiment.metrics):
        first = experiment.metrics[0]
        hours = f"{first.control_n} h before, {first.treatment_n} h after"
        return [[*run, NOT_YET, pill("not enough data yet"), hours, f"needs {MIN_HOURS} h each side", NOT_YET]]
    return [
        [
            *run,
            metric_name(metric.metric),
            pill(metric.verdict),
            estimate_label(metric),
            interval_label(metric),
            p_label(metric.holm_p),
        ]
        for metric in experiment.metrics
    ]


def change_takeaway(experiments: list[LabExperiment]) -> str:
    verdicts = [{metric.verdict for metric in experiment.metrics} for experiment in experiments]
    better = sum("better" in found for found in verdicts)
    worse = sum("worse" in found for found in verdicts)
    clear = sum(bool(found & CLEAR) for found in verdicts)
    if not clear:
        return f"None of the {len(experiments)} lab changes has a clear effect yet."
    moved = f"{clear} of {len(experiments)} lab changes moved a metric clearly"
    return f"{moved}: {better} for the better, {worse} for the worse."


def lab_experiments_table(experiments: list[LabExperiment], titles: dict[str, str], now: datetime) -> Table:
    return Table(
        [
            text("Game"),
            text("Shipped"),
            text("Metric"),
            text("Verdict"),
            number("Before → after"),
            number("Interval"),
            number("Adjusted p"),
        ],
        [row for experiment in experiments for row in experiment_rows(experiment, titles, now)],
        "No lab change has been measured yet.",
        change_takeaway(experiments) if experiments else None,
        None,
    )


def bandit_table(comparison: EstimatedMetric | None) -> Table:
    rows: list[list[Cell]] = (
        [
            [
                metric_name(comparison.metric),
                pill(comparison.verdict),
                estimate_label(comparison),
                interval_label(comparison),
                p_label(comparison.p_value),
            ]
        ]
        if comparison is not None and comparison.enough
        else []
    )
    takeaway = (
        None
        if comparison is None
        else f"{count_label(comparison.treatment_n)} bandit turns against {count_label(comparison.control_n)}"
        f" held out: {comparison.verdict}."
    )
    return Table(
        [text("Metric"), text("Verdict"), number("Held out → bandit"), number("Interval"), number("p")],
        rows,
        "The search bandit has not gathered enough turns yet.",
        takeaway,
        None,
    )


def value_range(lower: float, upper: float, label: Callable[[float], str]) -> str:
    return f"{label(lower)}–{label(upper)}"


def whole(value: float) -> str:
    return count_label(rounded(value))


def per_dollar(value: float | None, lower: float | None, upper: float | None) -> str:
    if value is None:
        return NOT_YET
    return whole(value) if lower is None or upper is None else f"{whole(value)} ({value_range(lower, upper, whole)})"


def promotion_dimensions_table(dimensions: list[PromotionDimension]) -> Table:
    rows: list[list[Cell]] = [
        [
            dimension_name(dimension.dimension),
            dimension.value,
            tenths(dimension.posts),
            f"{tenths(dimension.per_post)} ({value_range(dimension.lower, dimension.upper, tenths)})",
            bar(share_label(dimension.share), dimension.share, 1),
        ]
        for dimension in dimensions
    ]
    strongest = max(dimensions, key=lambda dimension: dimension.share) if dimensions else None
    return Table(
        [text("Choice"), text("Value"), number("Posts"), number("Engagement per post"), number("Next posts")],
        rows,
        "No Bluesky post has been scored yet.",
        None
        if strongest is None
        else f'The strongest lean: "{strongest.value}" as {dimension_name(strongest.dimension)},'
        f" in {share_label(strongest.share)} of the next posts.",
        None,
    )


def shorts_variants_table(variants: list[PromotionVariant]) -> Table:
    liked = [(variant.likes_per_dollar, variant) for variant in variants if variant.likes_per_dollar is not None]
    best = max(liked, key=lambda pair: pair[0])[1] if liked else None
    rows: list[list[Cell]] = [
        [
            source_name(variant.channel),
            variant.kind,
            str(variant.variant),
            count_label(variant.drafts),
            per_dollar(variant.views_per_dollar, variant.views_lower, variant.views_upper),
            per_dollar(variant.likes_per_dollar, variant.likes_lower, variant.likes_upper),
        ]
        for variant in variants
    ]
    return Table(
        [
            text("Channel"),
            text("Kind"),
            number("Variant"),
            number("Drafts"),
            number("Views per dollar"),
            number("Likes per dollar"),
        ],
        rows,
        "No promotion has been drafted yet.",
        None
        if best is None
        else f"Variant {best.variant} of the {best.kind} drafts on {source_name(best.channel)}"
        " draws the most likes per dollar.",
        None,
    )


def experiments_tile(changes: list[LabExperiment], comparisons: list[EngagementExperiment]) -> Tile:
    tests = {row.experiment for row in comparisons}
    clear_tests = {row.experiment for row in comparisons if row.verdict in CLEAR}
    clear_changes = [change for change in changes if any(metric.verdict in CLEAR for metric in change.metrics)]
    return Tile(
        "Experiments",
        count_label(len(changes) + len(tests)),
        f"{count_label(len(clear_changes) + len(clear_tests))} with a clear effect",
    )
