import asyncio
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session, defer

from retrospeedlab.addresses import WWW_URL

from ..config import DISCORD, OPENROUTER
from ..database import get_session
from ..discord.lab import LabPost, followed_up
from ..discord.settings import DiscordSettings
from ..games.collection import known_game, major
from ..games.runs import stored_run
from ..lakehouse.live import game_policy
from ..lakehouse.outbox import LAB_RUNS, publish
from ..lakehouse.payloads import lab_run_key, lab_run_payload
from ..live.router import live_game, live_run_game
from ..promotion.service import PROMOTED
from ..reports.model import game_reports
from ..upload_key import require_upload_key
from .announce import announce_lab, report_of
from .insight import Insight, insight
from .model import LabRun, LabRunResponse, LabRunSource, LabRunSummary, find
from .progress import measure_progress

DEPLOYED = "deployed"
RUN_PAGE = f"{WWW_URL}/progress"
router = APIRouter(prefix="/lab-runs", tags=["lab runs"])
SessionDependency = Annotated[Session, Depends(get_session)]


def game_page(game: str) -> str:
    return f"{RUN_PAGE}?game={game}"


def game_summaries(session: Session, game: str, major: int) -> list[LabRun]:
    runs = select(LabRun).where(LabRun.game == game, LabRun.major == major)
    return list(session.scalars(runs.options(defer(LabRun.timeline)).order_by(LabRun.stamp.desc())))


def summaries(session: Session) -> list[LabRun]:
    game = live_run_game()
    return [] if game is None else game_summaries(session, game.id, major(game.version))


async def game_insight(runs: list[LabRun], game: str | None) -> Insight:
    if OPENROUTER is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="The insight needs OpenRouter")
    if not runs:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No lab run yet")
    return await insight(OPENROUTER, runs, await asyncio.to_thread(game_policy, game))


@router.get("", response_model=list[LabRunSummary])
def read_lab_runs(session: SessionDependency) -> list[LabRun]:
    with session:
        return summaries(session)


@router.get("/insight", response_model=Insight)
async def read_insight(session: SessionDependency) -> Insight:
    return await game_insight(await asyncio.to_thread(read_lab_runs, session), live_game())


@router.get("/{game}/{stamp}", response_model=LabRunResponse)
def read_lab_run(game: str, stamp: str, session: SessionDependency) -> LabRun:
    lab_run = find(session, game, stamp)
    if lab_run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No lab run {stamp} of {game}")
    return lab_run


def follow_ups(settings: DiscordSettings, session: Session, game: str, measured: list[LabRun]) -> list[LabPost]:
    reports = game_reports(session, game)
    return [
        followed_up(settings, run, run.progress, report_of(run, reports), game_page(game))
        for run in measured
        if run.outcome == DEPLOYED and run.progress is not None
    ]


def moved_on(measured: list[LabRun]) -> list[tuple[str, float, float]]:
    return [
        (run.stamp, run.progress.hours, run.progress.seconds)
        for run in measured
        if run.outcome == DEPLOYED
        and run.progress is not None
        and run.progress.progressed
        and run.progress.hours is not None
    ]


@router.put("/{game}/{stamp}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
async def upsert_lab_run(
    game: str, stamp: str, source: LabRunSource, session: SessionDependency, tasks: BackgroundTasks
) -> None:
    known = await known_game(game)
    lab_run = find(session, game, stamp)
    created = lab_run is None
    if lab_run is None:
        lab_run = LabRun(game=game, major=major(known.version), stamp=stamp)
        session.add(lab_run)
    for field, value in source.model_dump().items():
        setattr(lab_run, field, value)
    publish(session, LAB_RUNS, lab_run_key(lab_run), lab_run_payload(lab_run))
    session.commit()
    logger.info(f"Lab run {stamp} of {game}: {source.outcome}")
    speedrun = stored_run(session, known)
    measured = [] if speedrun is None else measure_progress(session, lab_run, speedrun.history)
    if PROMOTED is not None and speedrun is not None:
        for moved_stamp, hours, moved in moved_on(measured):
            tasks.add_task(PROMOTED.scout.lab_progressed, game, speedrun.game.title, moved_stamp, hours, moved)
    if DISCORD is not None:
        posts = follow_ups(DISCORD, session, game, measured)
        tasks.add_task(announce_lab, DISCORD, OPENROUTER, game, stamp if created else None, posts, game_page(game))
