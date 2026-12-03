from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from sqlalchemy.orm import Session

from ..database import get_session
from ..games.collection import KnownGame
from ..highscores.router import client_address
from ..players.identity import OptionalPlayer
from .model import MAX_LEVEL, DeathSpot, GhostRun, PlayedAttempt
from .store import fastest_human, recent_deaths, saved_attempt

ATTEMPTS = parse("600/hour")

router = APIRouter(prefix="/ghosts", tags=["ghosts"])
limiter = MovingWindowRateLimiter(MemoryStorage())
SessionDependency = Annotated[Session, Depends(get_session)]
Level = Annotated[int, Query(ge=0, le=MAX_LEVEL)]


@router.post("/{slug}/attempts", status_code=status.HTTP_204_NO_CONTENT)
def record_attempt(
    game: KnownGame, played: PlayedAttempt, request: Request, player: OptionalPlayer, session: SessionDependency
) -> None:
    if played.version != game.version:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"{game.title} is at {game.version} now")
    if not limiter.hit(ATTEMPTS, "attempt", client_address(request)):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many attempts; try later")
    saved_attempt(session, game.slug, played, player)


@router.get("/{slug}/deaths")
def read_deaths(game: KnownGame, level: Level, session: SessionDependency) -> list[DeathSpot]:
    return recent_deaths(session, game.slug, game.version, level)


@router.get("/{slug}/run")
def read_ghost_run(game: KnownGame, session: SessionDependency) -> GhostRun:
    run = fastest_human(session, game.slug, game.version)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No human has won {game.title} yet")
    return run
