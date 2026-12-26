import asyncio
import gzip
import json
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..database import get_session, utc_now
from ..lab_runs.insight import Insight
from ..lab_runs.model import LabRun, LabRunSummary
from ..lab_runs.router import game_insight, game_summaries
from ..lakehouse.outbox import RUNS_SNAPSHOTS
from ..lakehouse.serving import game_reports as lake_reports
from ..live.knowledge import Learned
from ..live.movie_ram import MovieRam
from ..live.router import SNAPSHOT_MAX_BYTES, SPEEDRUN, live_game, validated_run
from ..live.speedrun import Speedrun
from ..reports.model import ReportResponse
from ..request_body import capped_body
from ..rotation.router import searched_games
from ..tech_stack.model import CollectionGame
from ..upload_key import require_upload_key
from .collection import KnownGame, collection, major
from .model import GameEntry, GameSpeedrun, run_summary
from .runs import remember_run, stored_knowledge, stored_run, stored_runs
from .videos import (
    LevelNumber,
    PartIndex,
    Screen,
    game_videos,
    level_response,
    save_part,
    screen_response,
    story_response,
)

SEARCHING_WITHIN = timedelta(minutes=10)

router = APIRouter(prefix="/games", tags=["games"])
SessionDependency = Annotated[Session, Depends(get_session)]
UploadKey = [Depends(require_upload_key)]
ContentType = Annotated[str, Header()]


def entry(game: CollectionGame, speedrun: Speedrun | None, live: str | None, searched: list[str]) -> GameEntry:
    fresh = speedrun is not None and utc_now() - speedrun.updated_at <= SEARCHING_WITHIN
    run = None if speedrun is None else run_summary(speedrun)
    return GameEntry(**game.model_dump(), searching=fresh and game.slug in searched, live=game.slug == live, run=run)


@router.get("")
async def read_games(session: SessionDependency) -> list[GameEntry]:
    games = (await collection()).games
    runs = await asyncio.to_thread(stored_runs, session, games)
    live = live_game()
    searched = searched_games(utc_now())
    return [entry(game, runs[game.slug] if game.slug in runs else None, live, searched) for game in games]


@router.put("/{slug}/snapshot", status_code=status.HTTP_204_NO_CONTENT, dependencies=UploadKey)
async def update_game_snapshot(game: KnownGame, request: Request, session: SessionDependency) -> None:
    metadata = json.loads(gzip.decompress(await capped_body(request, SNAPSHOT_MAX_BYTES)))["metadata"]
    if SPEEDRUN not in metadata:
        return
    speedrun = validated_run(metadata[SPEEDRUN])
    if speedrun.game.id != game.slug:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"The run of {speedrun.game.id} is not {game.slug}'s",
        )
    await asyncio.to_thread(remember_run, session, RUNS_SNAPSHOTS, game.slug, metadata[SPEEDRUN])


@router.get("/{slug}/speedrun")
def read_game_speedrun(game: KnownGame, session: SessionDependency) -> GameSpeedrun:
    speedrun = stored_run(session, game)
    if speedrun is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{game.title} has not been run yet")
    videos = game_videos(game.slug, game.version)
    return GameSpeedrun(
        **speedrun.model_dump(),
        run_video=videos.screens[Screen.RUN].version,
        movie_video=videos.screens[Screen.MOVIE].version,
        story_video=videos.story.version,
    )


@router.get("/{slug}/knowledge")
def read_game_knowledge(game: KnownGame, session: SessionDependency) -> Learned:
    learned = stored_knowledge(session, game)
    if learned is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{game.title} has not been run yet")
    return learned


@router.get("/{slug}/lab-runs", response_model=list[LabRunSummary])
def read_game_lab_runs(game: KnownGame, session: SessionDependency) -> list[LabRun]:
    with session:
        return game_summaries(session, game.slug, major(game.version))


@router.get("/{slug}/lab-runs/insight", response_model=Insight)
async def read_game_insight(game: KnownGame, session: SessionDependency) -> Insight:
    return await game_insight(await asyncio.to_thread(read_game_lab_runs, game, session), game.slug)


@router.get("/{slug}/reports")
def read_game_reports(game: KnownGame) -> list[ReportResponse]:
    return lake_reports(game.slug)


@router.api_route("/{slug}/story.mp4", methods=["GET", "HEAD"])
def read_game_story(game: KnownGame) -> FileResponse:
    return story_response(game_videos(game.slug, game.version))


@router.api_route("/{slug}/{screen}.mp4", methods=["GET", "HEAD"])
def read_game_video(game: KnownGame, screen: Screen) -> FileResponse:
    return screen_response(game_videos(game.slug, game.version), screen)


@router.put("/{slug}/{screen}.mp4/parts/{index}", status_code=status.HTTP_204_NO_CONTENT, dependencies=UploadKey)
async def upload_game_video_part(
    game: KnownGame, screen: Screen, index: PartIndex, last: bool, content_type: ContentType, request: Request
) -> None:
    await save_part(game_videos(game.slug, game.version).screens[screen], index, last, content_type, request)


@router.api_route("/{slug}/levels/{number}.mp4", methods=["GET", "HEAD"])
def read_game_level_video(game: KnownGame, number: LevelNumber) -> FileResponse:
    return level_response(game_videos(game.slug, game.version), number)


@router.put("/{slug}/levels/{number}.mp4/parts/{index}", status_code=status.HTTP_204_NO_CONTENT, dependencies=UploadKey)
async def upload_game_level_video_part(
    game: KnownGame, number: LevelNumber, index: PartIndex, last: bool, content_type: ContentType, request: Request
) -> None:
    await save_part(game_videos(game.slug, game.version).levels[number], index, last, content_type, request)


@router.put("/{slug}/movie-ram.json", status_code=status.HTTP_204_NO_CONTENT, dependencies=UploadKey)
def update_game_movie_ram(game: KnownGame, memory: MovieRam) -> None:
    game_videos(game.slug, game.version).memory.save(memory)
