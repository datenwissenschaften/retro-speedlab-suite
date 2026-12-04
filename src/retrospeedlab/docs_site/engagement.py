import math

from retrospeedlab.docs_site.cells import CLEAR, Cell, Table, number, pill, text
from retrospeedlab.docs_site.labels import NOT_YET, PERCENT, count_label, counted, fixed, rounded, sentence_case
from retrospeedlab.docs_site.payloads import EngagementExperiment, PlannedExperiment

RATE_SUFFIX = "_rate"
RUNNING = "running"
DECIDED = "decided"
EXPOSURES = {"site": "visits", "music": "game plays", "stream": "stream blocks"}


def is_rate(metric: str) -> bool:
    return metric.endswith(RATE_SUFFIX)


def shown(metric: str, value: float) -> str:
    return f"{fixed(value * PERCENT, 1)}%" if is_rate(metric) else fixed(value, 2)


def signed(metric: str, value: float) -> str:
    sign = "+" if value > 0 else ""
    return f"{sign}{fixed(value * PERCENT, 1)} pts" if is_rate(metric) else f"{sign}{fixed(value, 2)}"


def metric_label(metric: str) -> str:
    return metric.replace("_", " ")


def estimates_label(row: EngagementExperiment) -> str:
    if row.control_estimate is None or row.treatment_estimate is None:
        return f"{row.control} · {row.treatment}: {count_label(row.control_n + row.treatment_n)} so far"
    control = shown(row.metric, row.control_estimate)
    return f"{row.control} {control} · {row.treatment} {shown(row.metric, row.treatment_estimate)}"


def effect_label(row: EngagementExperiment) -> str:
    if row.effect is None or row.confidence is None or row.ci_lower is None or row.ci_upper is None:
        return NOT_YET
    interval = f"{signed(row.metric, row.ci_lower)} to {signed(row.metric, row.ci_upper)}"
    return f"{signed(row.metric, row.effect)} ({rounded(row.confidence * PERCENT)}% interval {interval})"


def exposure_label(row: PlannedExperiment) -> str:
    return f"{rounded(row.exposures_per_week)} {EXPOSURES[row.surface]} a week"


def sample_label(row: PlannedExperiment) -> str:
    if row.needed_per_arm is None:
        return f"{count_label(row.gathered_per_arm)} per arm"
    return f"{count_label(row.gathered_per_arm)} of {count_label(row.needed_per_arm)} per arm"


def weeks_label(weeks: float) -> str:
    whole = math.ceil(weeks)
    if whole == 0:
        return "enough data now"
    return "about 1 week" if whole == 1 else f"about {whole} weeks"


def decision_label(row: PlannedExperiment) -> str:
    if row.status == DECIDED:
        return DECIDED
    return "not at this traffic" if row.weeks_to_decision is None else weeks_label(row.weeks_to_decision)


def verdict_takeaway(experiments: list[EngagementExperiment]) -> str:
    clear = sum(row.verdict in CLEAR for row in experiments)
    if not clear:
        return f"No clear winner yet across {counted(len(experiments), 'comparison')}."
    return f"{clear} of {len(experiments)} comparisons show a clear effect."


def engagement_table(experiments: list[EngagementExperiment]) -> Table:
    rows: list[list[Cell]] = [
        [
            sentence_case(row.experiment),
            metric_label(row.metric),
            estimates_label(row),
            effect_label(row),
            pill(row.verdict),
        ]
        for row in experiments
    ]
    return Table(
        [text("Experiment"), text("Metric"), number("Control vs treatment"), number("Effect"), text("Verdict")],
        rows,
        "Not enough data yet.",
        verdict_takeaway(experiments) if experiments else None,
        None,
    )


def plan_takeaway(plan: list[PlannedExperiment]) -> str:
    running = [row for row in plan if row.status == RUNNING]
    weeks = [math.ceil(row.weeks_to_decision) for row in running if row.weeks_to_decision is not None]
    ready = weeks.count(0)
    lead = f"{len(running)} of {len(plan)} tests run now"
    if ready:
        return f"{lead}; {ready} can decide now."
    if weeks:
        return f"{lead}; the soonest decides in {weeks_label(min(weeks))}."
    return f"{lead}; none can decide at this traffic yet."


def plan_table(plan: list[PlannedExperiment]) -> Table:
    rows: list[list[Cell]] = [
        [
            sentence_case(row.experiment),
            pill(row.status),
            metric_label(row.metric),
            exposure_label(row),
            sample_label(row),
            decision_label(row),
        ]
        for row in plan
    ]
    return Table(
        [text("Test"), text("Status"), text("Judged on"), number("Audience"), number("Data"), text("Decision")],
        rows,
        "The first plan comes with the next nightly analysis.",
        plan_takeaway(plan) if plan else None,
        None,
    )
