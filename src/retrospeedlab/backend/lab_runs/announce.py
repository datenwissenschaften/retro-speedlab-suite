import asyncio
from datetime import timedelta

from sqlalchemy.orm import Session

from ..database import engine, utc_now
from ..discord.lab import LabPost, announce_all, finished
from ..discord.settings import DiscordSettings
from ..reports.model import Report, game_reports
from .model import LabRun, find
from .progress import stamp_time

REPORT_SUFFIX = ".md"
REPORT_SLACK = timedelta(minutes=5)
REPORT_WAIT = timedelta(minutes=20)
REPORT_POLL_SECONDS = 30.0


def report_of(run: LabRun, reports: list[Report]) -> Report | None:
    start = stamp_time(run.stamp)
    opens, closes = start - REPORT_SLACK, start + timedelta(minutes=run.minutes) + REPORT_SLACK
    times = {report.name: stamp_time(report.name.removesuffix(REPORT_SUFFIX)) for report in reports}
    during = [report for report in reports if opens <= times[report.name] <= closes]
    return min(during, key=lambda report: abs(times[report.name] - start)) if during else None


def lab_report(game: str, stamp: str) -> tuple[LabRun, Report | None]:
    with Session(engine) as session:
        run = find(session, game, stamp)
        if run is None:
            raise LookupError(f"No lab run {stamp} of {game}")
        return run, report_of(run, game_reports(session, game))


async def reported_post(settings: DiscordSettings, game: str, stamp: str, link: str) -> LabPost:
    deadline = utc_now() + REPORT_WAIT
    while True:
        run, report = await asyncio.to_thread(lab_report, game, stamp)
        if report is not None or utc_now() >= deadline:
            return finished(settings, run, report, link)
        await asyncio.sleep(REPORT_POLL_SECONDS)


async def announce_lab(
    settings: DiscordSettings,
    openrouter: dict[str, str] | None,
    game: str,
    created: str | None,
    follow_ups: list[LabPost],
    link: str,
) -> None:
    await announce_all(settings, openrouter, follow_ups)
    if created is not None:
        await announce_all(settings, openrouter, [await reported_post(settings, game, created, link)])
