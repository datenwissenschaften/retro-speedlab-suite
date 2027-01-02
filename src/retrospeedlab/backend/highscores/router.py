import asyncio
import base64
import binascii
from collections.abc import Coroutine
from secrets import token_urlsafe
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from loguru import logger
from sqlalchemy.orm import Session

from retrospeedlab.addresses import API_URL, GAMES_URL

from ..database import get_session
from ..games.collection import KnownGame, collection, current_run
from ..lakehouse.lake import GAME_PLAYS, ITCH_PLAYS
from ..lakehouse.serving import game_runs, human_levels, human_plays, human_scores
from ..live.speedrun import Speedrun
from ..players.identity import OptionalPlayer
from ..players.model import Player
from ..players.session import CALLBACK_PATH, PlayerSessions
from ..players.store import player_of
from ..tech_stack.collection import CollectionFile
from ..tech_stack.model import CollectionGame
from .board import game_board
from .discord_login import authorize_url
from .model import FRAME_RATE, Board, Claim, PlayedRun, ReachedLevel, ReachedRun, SavedRun, VerifiedRun
from .replay import RejectedRun, ReplayBusy, reached_run, verified_run
from .saving import Claims, saved_level, saved_run
from .settings import DiscordLogin

SUBMISSIONS = parse("10/hour")
ALL_SUBMISSIONS = parse("60/hour")
BUSY_RETRY_SECONDS = "60"
STATE_BYTES = 32
REDIRECT_URI = f"{API_URL}{CALLBACK_PATH}"
DISCORD_PROMPT = "none"

router = APIRouter(prefix="/highscores", tags=["highscores"])
submissions = MovingWindowRateLimiter(MemoryStorage())
SessionDependency = Annotated[Session, Depends(get_session)]


def lake_board(game: CollectionGame, runs: dict[str, Speedrun]) -> Board:
    speedrun = current_run(runs[game.slug] if game.slug in runs else None, game)
    plays, itch_plays = human_plays(GAME_PLAYS, game), human_plays(ITCH_PLAYS, game)
    return game_board(game, speedrun, human_scores(game), plays, itch_plays, human_levels(game))


@router.get("")
def read_boards(published: Annotated[CollectionFile, Depends(collection)]) -> list[Board]:
    runs = game_runs()
    return [lake_board(game, runs) for game in published.games]


@router.get("/{slug}")
def read_board(game: KnownGame) -> Board:
    return lake_board(game, game_runs())


def client_address(request: Request) -> str:
    if request.client is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The request names no client")
    return request.client.host


def decoded_inputs(run: PlayedRun) -> bytes:
    try:
        return base64.b64decode(run.inputs, validate=True)
    except binascii.Error as error:
        detail = "The inputs are no base64"
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail) from error


async def refused_as_http[Checked](check: Coroutine[None, None, Checked]) -> Checked:
    try:
        return await check
    except RejectedRun as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)) from error
    except TimeoutError as error:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="The replay took too long") from error
    except ReplayBusy as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Many runs are being replayed; try again in a minute",
            headers={"Retry-After": BUSY_RETRY_SECONDS},
        ) from error


def counted_submission(request: Request) -> None:
    if not submissions.hit(SUBMISSIONS, "highscore", client_address(request)):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many runs; try again later")
    if not submissions.hit(ALL_SUBMISSIONS, "highscore", "all"):
        detail = "Too many runs from everyone this hour; try again later"
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=detail)


def current_version(game: CollectionGame, run: PlayedRun) -> None:
    if run.version != game.version:
        detail = f"The board is for version {game.version}; reload the page to play it"
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def release_player_lookup(session: Session, player: Player | None) -> str | None:
    discord_id = player.discord_id if player is not None else None
    session.close()
    return discord_id


def save_signed_in_run(session: Session, discord_id: str, run: VerifiedRun, game: CollectionGame) -> SavedRun | None:
    player = player_of(session, discord_id)
    return None if player is None else saved_run(session, run, player, game)


def save_signed_in_level(session: Session, discord_id: str, run: ReachedRun) -> ReachedLevel | None:
    player = player_of(session, discord_id)
    return None if player is None else saved_level(session, run, player)


def sign_in_router(login: DiscordLogin, sessions: PlayerSessions, claims: Claims) -> APIRouter:
    sign_in = APIRouter(tags=["highscores"])

    # the replayed run waits for the player's Discord sign-in, bound to this browser
    def claimed(response: Response, game: CollectionGame, run: VerifiedRun | ReachedRun) -> str:
        state = token_urlsafe(STATE_BYTES)
        claims[state] = run
        sessions.start(response, state, f"{GAMES_URL}/{game.slug}/")
        return authorize_url(login, state, REDIRECT_URI, DISCORD_PROMPT, None)

    @sign_in.post("/highscores/{slug}/runs")
    async def submit_run(
        game: KnownGame,
        run: PlayedRun,
        request: Request,
        response: Response,
        player: OptionalPlayer,
        session: SessionDependency,
    ) -> Claim:
        current_version(game, run)
        inputs = decoded_inputs(run)
        counted_submission(request)
        discord_id = await asyncio.to_thread(release_player_lookup, session, player)
        verified = await refused_as_http(verified_run(game.slug, run, inputs))
        logger.info(f"A human won {game.slug} {verified.version} in {verified.frames} frames and the replay agrees")
        seconds = verified.frames / FRAME_RATE
        if discord_id is not None:
            saved = await asyncio.to_thread(save_signed_in_run, session, discord_id, verified, game)
            if saved is not None:
                return Claim(frames=verified.frames, seconds=seconds, sign_in=None, saved=saved)
        return Claim(frames=verified.frames, seconds=seconds, sign_in=claimed(response, game, verified), saved=None)

    @sign_in.post("/highscores/{slug}/levels")
    async def submit_level(
        game: KnownGame,
        run: PlayedRun,
        request: Request,
        response: Response,
        player: OptionalPlayer,
        session: SessionDependency,
    ) -> ReachedLevel:
        current_version(game, run)
        inputs = decoded_inputs(run)
        counted_submission(request)
        discord_id = await asyncio.to_thread(release_player_lookup, session, player)
        reached = await refused_as_http(reached_run(game.slug, run, inputs))
        if discord_id is not None:
            saved = await asyncio.to_thread(save_signed_in_level, session, discord_id, reached)
            if saved is not None:
                return saved
        return ReachedLevel(outcome="claimed", level=reached.level, sign_in=claimed(response, game, reached))

    return sign_in
