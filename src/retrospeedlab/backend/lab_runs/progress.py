from datetime import UTC, datetime, timedelta
from itertools import pairwise

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..live.speedrun import HistoryPoint
from .model import LabRun, LabRunProgress

STAMP_FORMAT = "%Y-%m-%dT%H%M"
SECONDS_PER_HOUR = 3600


def stamp_time(stamp: str) -> datetime:
    return datetime.strptime(stamp, STAMP_FORMAT).replace(tzinfo=UTC)


def ended(run: LabRun) -> datetime:
    return stamp_time(run.stamp) + timedelta(minutes=run.minutes)


def window_progress(start: datetime, end: datetime, history: list[HistoryPoint]) -> LabRunProgress | None:
    before = [point for point in history if point.at <= start]
    if not before:
        return None
    inside = [point for point in history if start < point.at <= end]
    if not inside:
        return LabRunProgress(progressed=False, hours=None, seconds=0.0)
    hours = (inside[0].at - start).total_seconds() / SECONDS_PER_HOUR
    seconds = inside[-1].seconds - before[-1].seconds
    return LabRunProgress(progressed=True, hours=round(hours, 2), seconds=round(seconds, 2))


def measure_progress(session: Session, latest: LabRun, history: list[HistoryPoint]) -> list[LabRun]:
    same_major = select(LabRun).where(LabRun.game == latest.game, LabRun.major == latest.major)
    runs = session.scalars(same_major.order_by(LabRun.stamp))
    measured = []
    for run, following in pairwise(runs):
        if run.progress is None:
            run.progress = window_progress(ended(run), stamp_time(following.stamp), history)
            measured += [run] if run.progress is not None else []
    session.commit()
    return measured
