from retrospeedlab.docs_site.payloads import BackendNumbers, LabNumbers, MaintainerNumbers, SourceNumber, TechStack
from retrospeedlab.docs_site.stack import IssueCounts, Row, issue_counts, live_groups


def number(source: str, metric: str, label: str, value: float) -> SourceNumber:
    return SourceNumber(source=source, metric=metric, label=label, value=value, unit="", window="now")


STACK = TechStack(
    module="retro-speedlab-suite",
    numbers=[
        number("umami", "visitors", "Visitors", 1200),
        number("bugsink", "open_issues", "Open issues", 3),
        number("bugsink", "resolved_issues", "Resolved issues", 41),
    ],
    backend=BackendNumbers(
        up_since="2026-11-30T10:00:00Z", requests=5000, median_response_ms=None, live_updates=7, movie_parts=2
    ),
    lab=LabNumbers(
        games=24, lab_runs=90, lab_runs_this_week=6, started_at="2026-11-01T01:35:00Z", latest_lab_run_at=None
    ),
    maintainer=MaintainerNumbers(runs=30, runs_this_week=4, pull_requests=12, resolved_issues=9, latest_run_at=None),
)


def test_the_suite_counts_its_open_and_resolved_bugsink_issues() -> None:
    assert issue_counts(STACK.numbers) == IssueCounts(3, 41)
    assert issue_counts([]) is None


def test_the_backend_parts_come_first_then_every_lake_source_by_name_with_its_rows() -> None:
    groups = live_groups(STACK)
    assert [group.title for group in groups] == ["API", "Lab", "Maintainer", "Bugsink", "Umami"]
    assert groups[0].rows[1] == Row("Requests served", "5,000", "since the last deploy")
    assert groups[0].rows[2].value == "—"
    assert groups[1].rows[3].value == "2026-11-01"
    assert groups[4].rows == [Row("Visitors", "1,200", "now")]
