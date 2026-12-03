from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from sqlalchemy.orm import Session

from ..database import get_session
from ..games.collection import KnownGame, collection_slug, known_game
from ..highscores.router import client_address
from ..players.identity import OptionalPlayer
from ..tech_stack.model import CollectionGame
from .model import Rating, VersionRatings
from .store import rated, summary

RATINGS = parse("30/hour")

router = APIRouter(prefix="/games", tags=["ratings"])
limiter = MovingWindowRateLimiter(MemoryStorage())
SessionDependency = Annotated[Session, Depends(get_session)]


async def rated_game(slug: Annotated[str, Depends(collection_slug)]) -> CollectionGame:
    return await known_game(slug)


@router.post("/{slug}/ratings", status_code=status.HTTP_204_NO_CONTENT)
def rate_game(
    game: Annotated[CollectionGame, Depends(rated_game)],
    rating: Rating,
    request: Request,
    player: OptionalPlayer,
    session: SessionDependency,
) -> None:
    if rating.version != game.version:
        detail = f"{game.title} is at {game.version}, not {rating.version}"
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)
    if not limiter.hit(RATINGS, "rating", client_address(request)):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many ratings; try later")
    rated(session, game.slug, rating, player)


@router.get("/{slug}/ratings")
def read_ratings(game: KnownGame, session: SessionDependency) -> list[VersionRatings]:
    return summary(session, game.slug)
