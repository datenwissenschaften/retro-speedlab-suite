import asyncio
from html import escape
from pathlib import Path
from string import Template
from typing import Annotated

import httpx
from cachetools import TTLCache
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, Response
from loguru import logger
from sqlalchemy.orm import Session

from retrospeedlab.addresses import API_URL, GAMES_URL
from retrospeedlab.experiments import EXPERIMENTS

from ..database import get_session
from ..games.collection import KnownGame
from .card import Card, card_png
from .facts import SHARE_TEXT, Shared, highscore, record

SHARE_URL = f"{API_URL}/share"
PAGE = Template(Path(__file__).with_name("page.html").read_text(encoding="utf-8"))
CARD_FILE = "card.png"
CACHE_SECONDS = 600
CACHED = 256
CACHE_CONTROL = {"Cache-Control": f"public, max-age={CACHE_SECONDS}"}
PAGE_POLICY = "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'"
REQUEST_TIMEOUT_SECONDS = 10.0

router = APIRouter(prefix="/share", tags=["share"])
SessionDependency = Annotated[Session, Depends(get_session)]
covers: TTLCache[str, bytes] = TTLCache(maxsize=CACHED, ttl=CACHE_SECONDS)
cards: TTLCache[Card, bytes] = TTLCache(maxsize=CACHED, ttl=CACHE_SECONDS)


def found(shared: Shared | None, missing: str) -> Shared:
    if shared is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=missing)
    return shared


def page(shared: Shared, url: str) -> HTMLResponse:
    fields = {"title": shared.title, "description": shared.description, "url": url, "link": shared.link}
    html = PAGE.substitute({name: escape(value) for name, value in fields.items()}, image=f"{url}/{CARD_FILE}")
    return HTMLResponse(html, headers={**CACHE_CONTROL, "Content-Security-Policy": PAGE_POLICY})


async def cover(slug: str) -> bytes:
    if (cached := covers.get(slug)) is not None:
        return cached
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.get(f"{GAMES_URL}/{slug}/cover.png")
        response.raise_for_status()
    covers[slug] = response.content
    return response.content


async def card_image(shared: Shared, slug: str) -> bytes:
    if (cached := cards.get(shared.card)) is not None:
        return cached
    image = card_png(shared.card, await cover(slug))
    cards[shared.card] = image
    return image


async def png(shared: Shared, slug: str) -> Response:
    try:
        image = await card_image(shared, slug)
    except httpx.HTTPError as error:
        logger.error(f"The cover of {slug} could not be fetched for a share card: {error}")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The cover is unreachable") from error
    return Response(image, media_type="image/png", headers=CACHE_CONTROL)


def shared_record(session: Session, game: KnownGame) -> Shared:
    with session:
        return found(record(session, game), f"The AI has no record on {game.slug} yet")


def shared_highscore(session: Session, game: KnownGame, run: str, tested: str | None) -> Shared:
    if tested is not None and tested not in EXPERIMENTS[SHARE_TEXT].variants:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=f"No share text {tested}")
    with session:
        return found(highscore(session, game, run, tested), f"No highscore on {game.slug} is shared as {run}")


@router.get("/{slug}/record")
def record_page(game: KnownGame, session: SessionDependency) -> HTMLResponse:
    return page(shared_record(session, game), f"{SHARE_URL}/{game.slug}/record")


@router.get(f"/{{slug}}/record/{CARD_FILE}")
async def record_card(game: KnownGame, session: SessionDependency) -> Response:
    return await png(await asyncio.to_thread(shared_record, session, game), game.slug)


@router.get("/{slug}/highscores/{run}")
def highscore_page(
    game: KnownGame, run: str, session: SessionDependency, share_text: str | None = None
) -> HTMLResponse:
    return page(shared_highscore(session, game, run, share_text), f"{SHARE_URL}/{game.slug}/highscores/{run}")


@router.get(f"/{{slug}}/highscores/{{run}}/{CARD_FILE}")
async def highscore_card(game: KnownGame, run: str, session: SessionDependency) -> Response:
    return await png(await asyncio.to_thread(shared_highscore, session, game, run, None), game.slug)
