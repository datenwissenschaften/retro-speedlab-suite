import asyncio

import httpx
from fastapi import HTTPException
from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from retrospeedlab.addresses import WWW_URL
from retrospeedlab.retry import transient_retry
from retrospeedlab.utm import utm_link

from ..database import engine
from ..discord.post import DISCORD_API, REQUEST_TIMEOUT_SECONDS, UTM_SOURCE, Announcement, announce
from ..discord.settings import DiscordSettings
from ..games.collection import collection
from ..highscores.model import FRAME_RATE
from ..narration.facts import clock
from ..players.model import ANONYMOUS
from .earners import Earner, earners
from .model import BeatAiBadge
from .settings import BadgeSettings

WATCH_SECONDS = 600
ROLE_NAME = "🤖 Beat the AI"
CAMPAIGN = "badge"
EXPECTED = (httpx.HTTPError, HTTPException, SQLAlchemyError, ValueError)


@transient_retry
async def granted(token: str, badges: BadgeSettings, discord_id: str) -> bool:
    url = f"{DISCORD_API}/guilds/{badges.guild}/members/{discord_id}/roles/{badges.beat_ai_role}"
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.put(url, headers={"Authorization": f"Bot {token}"})
    if response.status_code == httpx.codes.NOT_FOUND:
        return False
    response.raise_for_status()
    return True


def badge_post(discord: DiscordSettings, earner: Earner) -> Announcement:
    name = "An anonymous player" if earner.name == ANONYMOUS else earner.name
    text = (
        f"{name} beat the AI on {earner.game.title}: {clock(earner.frames / FRAME_RATE)} against the AI's "
        f"{clock(earner.ai_frames / FRAME_RATE)}, verified by replay. Everyone who beats the AI gets the "
        f"{ROLE_NAME} role."
    )
    title = f"{ROLE_NAME}: {name}"
    link = utm_link(f"{WWW_URL}/boards", UTM_SOURCE, CAMPAIGN, earner.game.slug)
    return Announcement(discord.announcements_channel, None, title, text, link)


async def award(discord: DiscordSettings, badges: BadgeSettings, earner: Earner) -> None:
    if not await granted(discord.token, badges, earner.discord_id):
        logger.info(f"Badges: a player who beat the AI on {earner.game.slug} is not on the Discord server yet")
        return
    with Session(engine) as session:
        session.add(BeatAiBadge(discord_id=earner.discord_id, game=earner.game.slug, frames=earner.frames))
        session.commit()
    logger.info(f"Badges: {ROLE_NAME} granted for {earner.game.slug}")
    await announce(discord.token, badge_post(discord, earner))


async def check_badges(discord: DiscordSettings, badges: BadgeSettings) -> None:
    games = (await collection()).games
    with Session(engine) as session:
        found = earners(session, games)
    for earner in found:
        await award(discord, badges, earner)


async def watch_badges(discord: DiscordSettings, badges: BadgeSettings) -> None:
    while True:
        try:
            await check_badges(discord, badges)
        except EXPECTED as error:
            logger.error(f"Badges: the {ROLE_NAME} roles were not granted: {error!r}")
        await asyncio.sleep(WATCH_SECONDS)
