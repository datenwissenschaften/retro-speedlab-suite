from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..lab_runs.model import LabRun
from ..reports.model import Report
from .model import LabAnalytics

REPORT_SUFFIX = ".md"
REPORT_TIME_FORMATS = ("%Y-%m-%dT%H%M", "%Y-%m-%d")
WEEK = timedelta(days=7)


def _report_time(name: str) -> datetime:
    stem = name.removesuffix(REPORT_SUFFIX)
    for time_format in REPORT_TIME_FORMATS:
        try:
            return datetime.strptime(stem, time_format).replace(tzinfo=UTC)
        except ValueError:
            continue
    raise ValueError(f"Lab report name {name!r} does not start with its run time")


def read_lab_analytics(session: Session) -> LabAnalytics:
    runs = {(game, _report_time(name)) for game, name in session.execute(select(Report.game, Report.name))} | {
        (game, _report_time(stamp)) for game, stamp in session.execute(select(LabRun.game, LabRun.stamp))
    }
    run_times = sorted(time for _, time in runs)
    return LabAnalytics(
        games=len({game for game, _ in runs}),
        lab_runs=len(run_times),
        lab_runs_this_week=sum(time >= datetime.now(UTC) - WEEK for time in run_times),
        started_at=run_times[0] if run_times else None,
        latest_lab_run_at=run_times[-1] if run_times else None,
    )
