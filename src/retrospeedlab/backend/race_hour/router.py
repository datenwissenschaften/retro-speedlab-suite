from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_session, utc_now
from ..games.collection import collection
from ..tech_stack.collection import CollectionFile
from .board import race_hour
from .model import RaceHour

router = APIRouter(tags=["race hour"])


@router.get("/race-hour")
def read_race_hour(
    published: Annotated[CollectionFile, Depends(collection)], session: Annotated[Session, Depends(get_session)]
) -> RaceHour:
    return race_hour(session, published.games, utc_now())
