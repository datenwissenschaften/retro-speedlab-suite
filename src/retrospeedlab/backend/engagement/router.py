import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from ..database import get_session, utc_now
from ..upload_key import require_stream_key
from .assignment import period_of
from .exposures import Exposure, Kept, keep
from .featured import STREAM_GAMES, FeaturedAnswer, featured
from .next_variant import NextVariant, next_variant
from .ranking import RankingAnswer, ranking
from .settings import ENGAGEMENT, SurfaceScope
from .shipped import shipped
from .variants import StreamVariants, VisitVariants, stream_variants, visit_variants

VISIT_PATTERN = r"^[A-Za-z0-9-]{8,64}$"
CAMPAIGN_PATTERN = r"^[a-z0-9_-]{1,64}$"
GAME_SLUG = re.compile(r"[a-z0-9_]{1,100}")
MAX_TURN_GAMES = 8

router = APIRouter(prefix="/engagement", tags=["engagement"])
Visit = Annotated[str, Path(pattern=VISIT_PATTERN)]
Campaign = Annotated[str, Path(pattern=CAMPAIGN_PATTERN)]
SessionDependency = Annotated[Session, Depends(get_session)]


def scoped(surface: str, scope: SurfaceScope) -> str:
    if surface not in ENGAGEMENT.surfaces or ENGAGEMENT.surfaces[surface].scope is not scope:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No {scope} surface is called {surface}")
    return surface


@router.get("/rankings/{surface}/visits/{visit}")
def visit_ranking(surface: str, visit: Visit) -> RankingAnswer:
    return ranking(ENGAGEMENT, scoped(surface, SurfaceScope.VISIT), visit, utc_now())


@router.get("/rankings/{surface}")
def period_ranking(surface: str) -> RankingAnswer:
    now = utc_now()
    return ranking(ENGAGEMENT, scoped(surface, SurfaceScope.PERIOD), period_of(now), now)


@router.get("/featured")
def featured_game(
    games: Annotated[list[str], Query(min_length=1, max_length=MAX_TURN_GAMES)],
) -> FeaturedAnswer:
    for game in games:
        if not GAME_SLUG.fullmatch(game):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"{game!r} is no game slug")
    now = utc_now()
    return featured(ENGAGEMENT, STREAM_GAMES, games, period_of(now), now)


@router.get("/variants/visits/{visit}")
def read_visit_variants(visit: Visit) -> VisitVariants:
    return visit_variants(ENGAGEMENT, visit)


@router.get("/variants/stream")
def read_stream_variants() -> StreamVariants:
    return stream_variants(ENGAGEMENT, utc_now())


@router.get("/variants/shipped")
def read_shipped(session: SessionDependency) -> dict[str, str]:
    return shipped(session)


@router.get("/variants/topics/{campaign}")
def read_next_variant(campaign: Campaign) -> NextVariant:
    return next_variant(ENGAGEMENT, campaign, period_of(utc_now()))


@router.post("/exposures", dependencies=[Depends(require_stream_key)])
def record_exposure(exposure: Exposure, session: SessionDependency) -> Kept:
    return keep(session, ENGAGEMENT, exposure)
