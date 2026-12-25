from typing import Annotated, get_args

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_session, utc_now
from ..games.collection import collection
from ..players.identity import SignedInPlayer
from ..tech_stack.collection import CollectionFile
from .archive import archived_boards, archived_seasons
from .boards import period_boards
from .challenge import weekly_challenge
from .champion import season_champion
from .daily import daily_challenge
from .model import BonusTheme, Challenge, Credit, Daily, Season, SeasonTheme, ThemePick
from .periods import month_of, named_season

SEASON_NAME = r"^\d{4}-(0[1-9]|1[0-2])$"

router = APIRouter(tags=["seasons"])
SessionDependency = Annotated[Session, Depends(get_session)]
Published = Annotated[CollectionFile, Depends(collection)]
SeasonName = Annotated[str, Path(pattern=SEASON_NAME)]


@router.get("/seasons")
def read_seasons(session: SessionDependency) -> list[str]:
    return [month_of(utc_now().date()).name, *archived_seasons(session)]


@router.get("/seasons/themes")
def read_themes() -> list[str]:
    return list(get_args(BonusTheme))


@router.get("/seasons/{name}")
def read_season(name: SeasonName, published: Published, session: SessionDependency) -> Season:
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
    theme = session.scalar(select(SeasonTheme.theme).where(SeasonTheme.season == name))
    credit = (
        None
        if champion is None
        else Credit(name=champion.name, won=len(champion.titles), boards=champion.boards, theme=theme)
    )
    return Season(season=name, starts=season.starts, ends=season.ends, boards=boards, champion=credit)


@router.put("/seasons/{name}/theme")
def pick_theme(name: SeasonName, pick: ThemePick, player: SignedInPlayer, session: SessionDependency) -> ThemePick:
    champion = season_champion(session, name) if archived_boards(session, name) else None
    if champion is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Season {name} has no champion")
    if champion.discord_id != player.discord_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the season's champion picks its theme")
    session.add(SeasonTheme(season=name, theme=pick.theme))
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Season {name}'s theme is picked") from error
    return pick


@router.get("/challenge")
def read_challenge(published: Published, session: SessionDependency) -> Challenge:
    return weekly_challenge(session, published.games, utc_now())


@router.get("/daily")
def read_daily(published: Published, session: SessionDependency) -> Daily:
    return daily_challenge(session, published.games, utc_now())
