import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import quote

import httpx
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import engine, utc_now
from ..discord.post import fetch
from .model import RecapPost

MEASURED_AFTER = timedelta(hours=24)
GIVEN_UP_AFTER = timedelta(days=7)
MEASURE_EVERY_SECONDS = 3600
PAGE = "100"


@dataclass(slots=True, frozen=True)
class Reactions:
    emojis: dict[str, int]
    reactors: int
    replies: int


def emoji_name(emoji: dict[str, Any]) -> str:
    return emoji["name"] if emoji["id"] is None else f"{emoji['name']}:{emoji['id']}"


def replies_to(messages: list[dict[str, Any]], message: str) -> int:
    references = [found["message_reference"] for found in messages if "message_reference" in found]
    return sum("message_id" in reference and reference["message_id"] == message for reference in references)


async def people(token: str, path: str, emojis: list[str]) -> int:
    reacted: set[str] = set()
    for emoji in emojis:
        # shortcut: reads the first 100 people per emoji; page with `after` once a recap draws more
        users = await fetch(token, f"{path}/reactions/{quote(emoji)}", {"limit": PAGE})
        reacted |= {user["id"] for user in users if not ("bot" in user and user["bot"])}
    return len(reacted)


async def read_reactions(token: str, channel: str, message: str) -> Reactions:
    path = f"/channels/{channel}/messages/{message}"
    posted = await fetch(token, path, {})
    reactions = posted["reactions"] if "reactions" in posted else []
    emojis = {emoji_name(reaction["emoji"]): reaction["count"] for reaction in reactions}
    # shortcut: counts replies among the next 100 messages; page with `after` once the channel gets busier
    later = await fetch(token, f"/channels/{channel}/messages", {"after": message, "limit": PAGE})
    thread = posted["thread"]["message_count"] if "thread" in posted else 0
    return Reactions(emojis, await people(token, path, list(emojis)), replies_to(later, message) + thread)


def due(session: Session, now: datetime) -> list[RecapPost]:
    unmeasured = select(RecapPost).where(
        RecapPost.measured.is_(None),
        RecapPost.posted <= now - MEASURED_AFTER,
        RecapPost.posted > now - GIVEN_UP_AFTER,
    )
    return list(session.scalars(unmeasured))


async def measure_due(token: str, now: datetime) -> None:
    with Session(engine) as session:
        for post in due(session, now):
            try:
                found = await read_reactions(token, post.channel, post.message)
            except httpx.HTTPError as error:
                logger.warning(f"Discord: the recap {post.message} was not measured: {error!r}")
                continue
            post.emojis, post.reactors, post.replies = found.emojis, found.reactors, found.replies
            post.score, post.measured = found.reactors + found.replies, now
            session.commit()


async def measure_recaps(token: str) -> None:
    while True:
        await measure_due(token, utc_now())
        await asyncio.sleep(MEASURE_EVERY_SECONDS)
