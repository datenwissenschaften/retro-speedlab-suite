from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..maintainer.model import MaintainerRun
from .model import MaintainerAnalytics

WEEK = timedelta(days=7)


def read_maintainer_analytics(session: Session) -> MaintainerAnalytics:
    runs = list(session.scalars(select(MaintainerRun).order_by(MaintainerRun.finished_at)))
    finished = [run.finished_at.replace(tzinfo=UTC) for run in runs]
    return MaintainerAnalytics(
        runs=len(runs),
        runs_this_week=sum(time >= datetime.now(UTC) - WEEK for time in finished),
        pull_requests=sum(run.pull_requests for run in runs),
        resolved_issues=sum(run.resolved_issues for run in runs),
        latest_run_at=finished[-1] if finished else None,
    )
