from dataclasses import dataclass

from retrospeedlab.docs_site.labels import NOT_YET, count_label, rounded
from retrospeedlab.docs_site.lake import number_label, source_name
from retrospeedlab.docs_site.payloads import SourceNumber, TechStack

BUGSINK = "bugsink"
OPEN_ISSUES = "open_issues"
RESOLVED_ISSUES = "resolved_issues"
SINCE_DEPLOY = "since the last deploy"
ALL_TIME = "all time"
THIS_WEEK = "last 7 days"
DAY_LENGTH = len("2026-12-02")


@dataclass(slots=True, frozen=True)
class Row:
    label: str
    value: str
    window: str


@dataclass(slots=True, frozen=True)
class LiveGroup:
    title: str
    rows: list[Row]


@dataclass(slots=True, frozen=True)
class IssueCounts:
    open: int
    resolved: int


def when(moment: str | None) -> str:
    return NOT_YET if moment is None else moment[:DAY_LENGTH]


def issue_counts(numbers: list[SourceNumber]) -> IssueCounts | None:
    found = {number.metric: number for number in numbers if number.source == BUGSINK}
    if OPEN_ISSUES not in found or RESOLVED_ISSUES not in found:
        return None
    return IssueCounts(int(found[OPEN_ISSUES].value), int(found[RESOLVED_ISSUES].value))


def lake_groups(numbers: list[SourceNumber]) -> list[LiveGroup]:
    return [
        LiveGroup(
            source_name(source),
            [Row(number.label, number_label(number), number.window) for number in numbers if number.source == source],
        )
        for source in sorted({number.source for number in numbers})
    ]


def live_groups(stack: TechStack) -> list[LiveGroup]:
    backend, lab, maintainer = stack.backend, stack.lab, stack.maintainer
    median = NOT_YET if backend.median_response_ms is None else f"{rounded(backend.median_response_ms)} ms"
    return [
        LiveGroup(
            "API",
            [
                Row("Up since", when(backend.up_since), SINCE_DEPLOY),
                Row("Requests served", count_label(backend.requests), SINCE_DEPLOY),
                Row("Median response", median, SINCE_DEPLOY),
                Row("Live updates", count_label(backend.live_updates), SINCE_DEPLOY),
                Row("Movie parts relayed", count_label(backend.movie_parts), SINCE_DEPLOY),
            ],
        ),
        LiveGroup(
            "Lab",
            [
                Row("Games on the bench", count_label(lab.games), ALL_TIME),
                Row("Lab runs", count_label(lab.lab_runs), ALL_TIME),
                Row("Lab runs", count_label(lab.lab_runs_this_week), THIS_WEEK),
                Row("First lab run", when(lab.started_at), ALL_TIME),
                Row("Latest lab run", when(lab.latest_lab_run_at), ALL_TIME),
            ],
        ),
        LiveGroup(
            "Maintainer",
            [
                Row("Runs", count_label(maintainer.runs), ALL_TIME),
                Row("Runs", count_label(maintainer.runs_this_week), THIS_WEEK),
                Row("Pull requests opened", count_label(maintainer.pull_requests), ALL_TIME),
                Row("Bugsink issues fixed", count_label(maintainer.resolved_issues), ALL_TIME),
                Row("Latest run", when(maintainer.latest_run_at), ALL_TIME),
            ],
        ),
        *lake_groups(stack.numbers),
    ]
