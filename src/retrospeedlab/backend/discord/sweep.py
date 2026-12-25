import asyncio
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import httpx
from loguru import logger
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import engine, utc_now
from ..race_hour.herald import RACE_TITLE
from ..recap.model import RecapPost
from ..recap.reactions import GIVEN_UP_AFTER
from ..recap.text import TITLE as RECAP_TITLE
from ..seasons.herald import CHALLENGE_TITLE
from .post import fetch, remove
from .settings import DiscordSettings

SWEEP_SECONDS = 3600
KEPT_FOR = timedelta(days=7)
NOTICE_KEPT_FOR = timedelta(days=1)
# shortcut: reads eight days back, so a post older than that stays; read further back once one slips past
LOOKED_BACK = timedelta(days=8)
PAGE = 100
LIVE_NOTICE = re.compile(r"\*\*StreamElements\*\*: .*is now live")
EXPECTED = (httpx.HTTPError, SQLAlchemyError)

Message = dict[str, Any]
Rule = Callable[[list[Message], datetime], list[Message]]


@dataclass(slots=True, frozen=True)
class Tidy:
    name: str
    channel: str
    obsolete: Rule


def posted(message: Message) -> datetime:
    return datetime.fromisoformat(message["timestamp"])


def titled(message: Message, text: str) -> bool:
    return any(text in embed["title"] for embed in message["embeds"] if "title" in embed)


def superseded(messages: list[Message], kind: Callable[[Message], bool]) -> list[Message]:
    # Discord lists the newest message first, so every later one of a kind has a newer one
    return [message for message in messages if kind(message)][1:]


def aged(messages: list[Message], now: datetime) -> list[Message]:
    return [message for message in messages if now - posted(message) > KEPT_FOR]


def uncounted_recaps(now: datetime) -> set[str]:
    waiting = select(RecapPost.message).where(RecapPost.measured.is_(None), RecapPost.posted > now - GIVEN_UP_AFTER)
    with Session(engine) as session:
        return set(session.scalars(waiting))


def obsolete_announcements(messages: list[Message], now: datetime) -> list[Message]:
    # the recap learner still counts the reactions to a recap, so it stays until they are counted
    uncounted = uncounted_recaps(now)
    recaps = superseded(messages, lambda message: titled(message, RECAP_TITLE))
    challenges = superseded(messages, lambda message: titled(message, CHALLENGE_TITLE))
    races = superseded(messages, lambda message: titled(message, RACE_TITLE))
    return [recap for recap in recaps if recap["id"] not in uncounted] + challenges + races


def obsolete_live_notices(messages: list[Message], now: datetime) -> list[Message]:
    return superseded(messages, lambda message: LIVE_NOTICE.match(message["content"]) is not None)


# a post with a thread is an alert or an ask, which repo-steward removes itself once it is resolved
def stale_notices(messages: list[Message], now: datetime) -> list[Message]:
    return [message for message in messages if "thread" not in message and now - posted(message) > NOTICE_KEPT_FOR]


def tidies(discord: DiscordSettings, twitch_chat: str | None, owner_channel: str | None) -> list[Tidy]:
    channels = [
        Tidy("records", discord.records_channel, aged),
        Tidy("clips", discord.clips_channel, aged),
        Tidy("announcements", discord.announcements_channel, obsolete_announcements),
    ]
    if twitch_chat is not None:
        channels.append(Tidy("the Twitch chat relay", twitch_chat, obsolete_live_notices))
    if owner_channel is not None:
        channels.append(Tidy("the owner's channel", owner_channel, stale_notices))
    return channels


async def recent(token: str, channel: str, since: datetime) -> list[Message]:
    found: list[Message] = []
    params = {"limit": str(PAGE)}
    while True:
        page = await fetch(token, f"/channels/{channel}/messages", params)
        found += [message for message in page if posted(message) > since]
        if len(page) < PAGE or posted(page[-1]) <= since:
            return found
        params = {"limit": str(PAGE), "before": page[-1]["id"]}


async def sweep(token: str, channels: list[Tidy], now: datetime) -> None:
    bot = (await fetch(token, "/users/@me", {}))["id"]
    for tidy in channels:
        messages = await recent(token, tidy.channel, now - LOOKED_BACK)
        own = [message for message in messages if message["author"]["id"] == bot and not message["pinned"]]
        obsolete = tidy.obsolete(own, now)
        for message in obsolete:
            await remove(token, tidy.channel, message["id"])
        if obsolete:
            logger.info(f"Discord: removed {len(obsolete)} obsolete posts from {tidy.name}")


async def sweep_regularly(token: str, channels: list[Tidy]) -> None:
    while True:
        try:
            await sweep(token, channels, utc_now())
        except EXPECTED as error:
            logger.error(f"Discord: obsolete posts were not removed: {error!r}")
        await asyncio.sleep(SWEEP_SECONDS)
