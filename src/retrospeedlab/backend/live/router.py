import asyncio
import gzip
import json
from email.utils import format_datetime
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from fastapi.responses import FileResponse
from loguru import logger
from pydantic import ValidationError
from sqlalchemy.orm import Session

from ..commentary.commentary import Commentary
from ..commentary.feed import CommentaryFeed
from ..config import VIDEO_DIR
from ..database import get_session, utc_now
from ..games.collection import collection_slug
from ..games.runs import remember_run, reported_run
from ..games.videos import GameVideos, LevelNumber, Screen, game_videos, level_response, screen_response
from ..lakehouse.outbox import RUNS_LIVE
from ..lakehouse.serving import live_speedrun
from ..perks.board import PerkBoard, Perks, Pick
from ..perks.picked import lab_on_air, picked_snapshot
from ..questions.answers import Answers
from ..questions.board import AnswerBoard
from ..request_body import capped_body
from ..streamelements.events import StreamEvents, read_stream_events
from ..upload_key import require_stream_key, require_upload_key
from .attempts import MAX_BYTES as ATTEMPTS_MAX_BYTES
from .attempts import AttemptsMosaic
from .knowledge import Learned, read_learned
from .movie_ram import VERSION_PATTERN
from .overlay import BLOCKED, Heartbeat, ObsReport, OverlayBoard, TwitchState
from .speedrun import Game, Speedrun
from .store import SNAPSHOT, LiveStore

LIVE_DIRECTORY = "live"
FRESH = {"Cache-Control": "no-store", "Content-Encoding": "gzip"}
SPEEDRUN = "speedrun"
COMMENTARY_LINES = 20
ANSWERS = 10
JPEG = "image/jpeg"
NO_CACHE = "no-cache"
SEEDS = "X-Seeds"
SNAPSHOT_MAX_BYTES = 16 * 1024 * 1024
PERKS_FILE = "perks/perks.json"

router = APIRouter(prefix="/live", tags=["live"])
StreamKey = [Depends(require_stream_key)]
store = LiveStore(VIDEO_DIR / LIVE_DIRECTORY)
commentary = CommentaryFeed(COMMENTARY_LINES)
attempts = AttemptsMosaic()
questions = AnswerBoard(ANSWERS)
overlay = OverlayBoard()
perks = PerkBoard(VIDEO_DIR / PERKS_FILE)
SessionDependency = Annotated[Session, Depends(get_session)]
UploadKey = [Depends(require_upload_key)]


def _require(name: str) -> None:
    if name not in store.documents:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The lab has not streamed yet")


def _document(name: str) -> Response:
    _require(name)
    return Response(store.document(name), media_type="application/json", headers=FRESH)


def shown_pick() -> Pick | None:
    pick = perks.shown(utc_now()).pick
    return None if pick is None or lab_on_air(store.metadata()) else pick


@router.get("/snapshot", dependencies=StreamKey)
def read_snapshot(session: SessionDependency) -> Response:
    _require(SNAPSHOT)
    pick = shown_pick()
    reported = None if pick is None else reported_run(session, pick.game)
    if pick is None or reported is None:
        return _document(SNAPSHOT)
    return Response(
        picked_snapshot(store.document(SNAPSHOT), reported, pick), media_type="application/json", headers=FRESH
    )


@router.get("/perks", dependencies=StreamKey)
def read_perks() -> Perks:
    return perks.shown(utc_now())


def _reported_run() -> dict:
    _require(SNAPSHOT)
    metadata = store.metadata()
    if SPEEDRUN not in metadata:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The search has not reported a run yet")
    return metadata[SPEEDRUN]


def _speedrun() -> Speedrun:
    return Speedrun.model_validate(_reported_run())


@router.get("/speedrun")
def read_speedrun() -> Speedrun:
    speedrun = live_speedrun()
    if speedrun is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The lake holds no live run yet")
    return speedrun


def live_run_game() -> Game | None:
    if SNAPSHOT not in store.documents or SPEEDRUN not in store.metadata():
        return None
    return _speedrun().game


def live_game() -> str | None:
    game = live_run_game()
    return None if game is None else game.id


@router.get("/knowledge")
def read_knowledge() -> Learned:
    return read_learned(_reported_run())


@router.get("/commentary")
def read_commentary() -> Commentary:
    return Commentary(lines=commentary.lines())


@router.get("/questions")
def read_questions() -> Answers:
    return Answers(items=questions.items())


@router.get("/attempts.jpg")
def read_attempts() -> Response:
    if not attempts.fresh():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No search is running")
    if SNAPSHOT in store.documents and shown_pick() is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="A viewer's pick is on stream")
    headers = {
        "Cache-Control": NO_CACHE,
        "Last-Modified": format_datetime(attempts.received_at, usegmt=True),
        SEEDS: ",".join(map(str, attempts.seeds)),
    }
    return Response(attempts.jpeg, media_type=JPEG, headers=headers)


@router.put("/attempts.jpg", status_code=status.HTTP_204_NO_CONTENT, dependencies=UploadKey)
async def update_attempts(x_seeds: Annotated[str, Header()], request: Request) -> None:
    try:
        attempts.save(await capped_body(request, ATTEMPTS_MAX_BYTES), [int(seed) for seed in x_seeds.split(",")])
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)) from error


@router.post("/heartbeat", status_code=status.HTTP_204_NO_CONTENT, dependencies=StreamKey)
def receive_heartbeat(beat: Heartbeat) -> None:
    overlay.receive(beat, utc_now())
    logger.info(beat.line())


@router.post("/obs", status_code=status.HTTP_204_NO_CONTENT, dependencies=StreamKey)
def receive_obs_report(report: ObsReport) -> None:
    if report.action == BLOCKED:
        logger.warning(report.line())
        return
    logger.info(report.line())


@router.get("/twitch", dependencies=StreamKey)
def read_twitch() -> TwitchState:
    return overlay.twitch(utc_now())


@router.get("/stream-events", dependencies=StreamKey)
async def read_events() -> StreamEvents:
    try:
        return await read_stream_events()
    except httpx.HTTPStatusError as error:
        # The lake's hourly StreamElements load raises the alert when the token stays refused.
        logger.warning(f"StreamElements did not answer the stream events: {error!r}")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="StreamElements is unreachable") from error


def validated_run(reported: dict) -> Speedrun:
    try:
        speedrun = Speedrun.model_validate(reported)
        read_learned(reported)
    except ValidationError as error:
        logger.error(f"The search sent a run the stream cannot show: {error}")
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)) from error
    return speedrun


@router.put("/snapshot", status_code=status.HTTP_204_NO_CONTENT, dependencies=UploadKey)
async def update_snapshot(request: Request, session: SessionDependency) -> None:
    body = await capped_body(request, SNAPSHOT_MAX_BYTES)
    metadata = json.loads(gzip.decompress(body))["metadata"]
    speedrun = validated_run(metadata[SPEEDRUN]) if SPEEDRUN in metadata else None
    game = None if speedrun is None else await collection_slug(speedrun.game.id)
    store.save_document(SNAPSHOT, body)
    if game is not None:
        await asyncio.to_thread(remember_run, session, RUNS_LIVE, game, metadata[SPEEDRUN])


def _live_videos() -> GameVideos:
    game = live_run_game()
    if game is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The lab has not streamed yet")
    pick = shown_pick()
    return game_videos(game.id, game.version) if pick is None else game_videos(pick.game, pick.version)


@router.get("/{screen}.mp4")
def read_live_video(screen: Screen) -> FileResponse:
    return screen_response(_live_videos(), screen)


@router.get("/levels/{number}.mp4")
def read_live_level_video(number: LevelNumber) -> FileResponse:
    return level_response(_live_videos(), number)


@router.get("/movie-ram.json")
def read_movie_ram(v: Annotated[str, Query(pattern=VERSION_PATTERN)]) -> FileResponse:
    path = _live_videos().memory.path(v)
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No memory of movie {v}")
    headers = {"Cache-Control": NO_CACHE, "ETag": f'"{v}"'}
    return FileResponse(path, media_type="application/json", headers=headers)
