from dataclasses import dataclass
from pathlib import Path

import httpx
from fastapi import HTTPException
from sqlalchemy.orm import Session

from retrospeedlab.addresses import WWW_URL

from ..games.collection import known_game
from ..share.facts import record
from ..share.router import CARD_FILE, SHARE_URL, card_image
from .drafts import PromotionDraft
from .event import RECORD, WON

SHARED_RECORD = (RECORD, WON)
SITE_IMAGE_FILE = "og-image.jpg"
SITE_IMAGE = f"{WWW_URL}/images/social/{SITE_IMAGE_FILE}"
REQUEST_TIMEOUT_SECONDS = 10.0


@dataclass(slots=True, frozen=True)
class Picture:
    link: str
    name: str
    image: bytes


async def record_card(session: Session, slug: str) -> bytes:
    try:
        game = await known_game(slug)
    except HTTPException as error:
        raise ValueError(f"The share card of {slug} cannot be made: {error.detail}") from error
    shared = record(session, game)
    if shared is None:
        raise ValueError(f"The share card of {slug} cannot be made: the AI has no run on V{game.version}")
    return await card_image(shared, slug)


async def site_image() -> bytes:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.get(SITE_IMAGE)
        response.raise_for_status()
    return response.content


async def picture(session: Session, draft: PromotionDraft) -> Picture:
    if draft.media is not None:
        still = Path(draft.media)
        return Picture(draft.published_link, still.name, still.read_bytes())
    if draft.kind in SHARED_RECORD and draft.game is not None:
        return Picture(f"{SHARE_URL}/{draft.game}/record", CARD_FILE, await record_card(session, draft.game))
    return Picture(draft.published_link, SITE_IMAGE_FILE, await site_image())
