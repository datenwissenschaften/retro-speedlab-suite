from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from ..database import get_session, utc_now
from ..games.collection import collection
from ..tech_stack.collection import CollectionFile
from .archive import archived_boards, archived_seasons
from .boards import period_boards
from .challenge import weekly_challenge
from .champion import season_champion
from .daily import daily_challenge
from .model import Challenge, Credit, Daily, Season
from .periods import month_of, named_season

SEASON_NAME = r"^\d{4}-(0[1-9]|1[0-2])$"

router = APIRouter(tags=["seasons"])
SessionDependency = Annotated[Session, Depends(get_session)]
Published = Annotated[CollectionFile, Depends(collection)]


@router.get("/seasons")
def read_seasons(session: SessionDependency) -> list[str]:
    return [month_of(utc_now().date()).name, *archived_seasons(session)]


@router.get("/seasons/{name}")
def read_season(
    name: Annotated[str, Path(pattern=SEASON_NAME)], published: Published, session: SessionDependency
) -> Season:
    season = named_season(name)
    if season.name == month_of(utc_now().date()).name:
        return Season(
            season=name,
            starts=season.starts,
            ends=season.ends,
            boards=period_boards(session, published.games, season),
            champion=None,
        )
    boards = archived_boards(session, name)
    if not boards:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No season {name} is archived")
    champion = season_champion(session, name)
    credit = None if champion is None else Credit(name=champion.name, won=len(champion.titles), boards=champion.boards)
    return Season(season=name, starts=season.starts, ends=season.ends, boards=boards, champion=credit)


@router.get("/challenge")
def read_challenge(published: Published, session: SessionDependency) -> Challenge:
    return weekly_challenge(session, published.games, utc_now())


@router.get("/daily")
def read_daily(published: Published, session: SessionDependency) -> Daily:
    return daily_challenge(session, published.games, utc_now())
