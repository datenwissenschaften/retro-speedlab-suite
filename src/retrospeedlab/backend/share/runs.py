import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, Response
from itsdangerous import BadSignature, URLSafeSerializer
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import PLAYER_SESSION_KEY
from ..database import get_session
from ..games.collection import KnownGame
from ..highscores.model import PlayedRun
from ..highscores.router import verified_submission
from ..tech_stack.model import CollectionGame
from .facts import Shared, shared_run
from .router import CARD_FILE, SHARE_URL, page, png

RUN_SALT = "shared-run"

router = APIRouter(prefix="/share", tags=["share"])
SessionDependency = Annotated[Session, Depends(get_session)]
signer = URLSafeSerializer(PLAYER_SESSION_KEY, salt=RUN_SALT)


class SharedRun(BaseModel):
    url: str
    text: str


def run_url(game: CollectionGame, token: str) -> str:
    return f"{SHARE_URL}/{game.slug}/runs/{token}"


def facts(session: Session, game: CollectionGame, version: str, frames: int) -> Shared:
    with session:
        return shared_run(session, game, version, frames)


def signed_facts(session: Session, game: CollectionGame, token: str) -> Shared:
    try:
        slug, version, frames = signer.loads(token)
    except BadSignature as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No run is shared as this") from error
    if slug != game.slug:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"This run is not shared on {game.slug}")
    return facts(session, game, version, frames)


@router.post("/{slug}/runs")
async def share_run(game: KnownGame, run: PlayedRun, request: Request, session: SessionDependency) -> SharedRun:
    verified = await verified_submission(game, run, request)
    shared = await asyncio.to_thread(facts, session, game, verified.version, verified.frames)
    token = signer.dumps([game.slug, verified.version, verified.frames])
    return SharedRun(url=run_url(game, token), text=shared.title)


@router.get("/{slug}/runs/{token}")
def run_page(game: KnownGame, token: str, session: SessionDependency) -> HTMLResponse:
    return page(signed_facts(session, game, token), run_url(game, token))


@router.get(f"/{{slug}}/runs/{{token}}/{CARD_FILE}")
async def run_card(game: KnownGame, token: str, session: SessionDependency) -> Response:
    return await png(await asyncio.to_thread(signed_facts, session, game, token), game.slug)
