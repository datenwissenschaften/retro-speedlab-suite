import asyncio
from datetime import datetime

import httpx
from fastapi import HTTPException
from loguru import logger
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from retrospeedlab.addresses import GAMES_URL, WWW_URL
from retrospeedlab.retry import transient_retry
from retrospeedlab.utm import utm_link

from ..database import engine, utc_now
from ..discord.post import DISCORD_API, REQUEST_TIMEOUT_SECONDS, UTM_SOURCE, Announcement, announce
from ..discord.settings import DiscordSettings
from ..games.collection import collection
from ..narration.facts import clock
from ..players.model import ANONYMOUS
from .archive import archive_finished_season
from .challenge import weekly_challenge
from .champion import Champion, season_champion
from .model import AnnouncedChallenge, Challenge, CrownedSeason, Winner
from .periods import SEASON_FORMAT, finished_season

WATCH_SECONDS = 600
EXPECTED = (httpx.HTTPError, HTTPException, SQLAlchemyError, ValueError)
CHALLENGE, WINNER, CHAMPION = "challenge", "winner", "champion"
CHALLENGE_TITLE = "🎯 Weekly challenge:"
CHAMPION_ROLE = "🏆 Season champion"
THEME_INVITATION = "Champion, sign in on the boards page and pick the theme of my next bonus level."


def ai_text(ai_seconds: float | None) -> str:
    return "The AI has not beaten it yet." if ai_seconds is None else f"The AI's record is {clock(ai_seconds)}."


def challenge_post(discord: DiscordSettings, challenge: Challenge) -> Announcement:
    board = challenge.board
    ai = [entry.seconds for entry in board.entries if entry.ai]
    text = (
        f"This week's game is {board.title} (v{board.version}). {ai_text(ai[0] if ai else None)} "
        "The fastest verified human run by Sunday 23:59 UTC gets a shout-out on stream and here."
    )
    title = f"{CHALLENGE_TITLE} {board.title}"
    link = utm_link(f"{GAMES_URL}/{board.game}/", UTM_SOURCE, CHALLENGE, f"{challenge.week}:{board.game}")
    return Announcement(discord.announcements_channel, None, title, text, link)


def shout_out(discord: DiscordSettings, won: Winner) -> Announcement:
    beaten = won.ai_seconds is not None and won.seconds < won.ai_seconds
    verdict = "That beats the AI." if beaten else ai_text(won.ai_seconds)
    text = (
        f"{won.name} ran {won.title} in {clock(won.seconds)}, the fastest verified human run of {won.week}. {verdict}"
    )
    title = f"🏅 Weekly challenge winner: {won.name}"
    link = utm_link(f"{WWW_URL}/boards", UTM_SOURCE, WINNER, f"{won.week}:{won.game}")
    return Announcement(discord.announcements_channel, None, title, text, link)


def listed(titles: list[str]) -> str:
    return titles[0] if len(titles) == 1 else f"{', '.join(titles[:-1])} and {titles[-1]}"


def champion_post(discord: DiscordSettings, season: str, champion: Champion) -> Announcement:
    name = "An anonymous player" if champion.name == ANONYMOUS else champion.name
    month = datetime.strptime(season, SEASON_FORMAT).strftime("%B %Y")
    text = (
        f"{name} won {len(champion.titles)} of the season's {champion.boards} boards: {listed(champion.titles)}. "
        f"The champion of each month's season gets the {CHAMPION_ROLE} role. {THEME_INVITATION}"
    )
    link = utm_link(f"{WWW_URL}/boards", UTM_SOURCE, CHAMPION, season)
    return Announcement(discord.announcements_channel, None, f"{CHAMPION_ROLE} of {month}: {name}", text, link)


async def champion_role(client: httpx.AsyncClient, guild: str) -> str:
    roles = await client.get(f"{DISCORD_API}/guilds/{guild}/roles")
    roles.raise_for_status()
    found = [role["id"] for role in roles.json() if role["name"] == CHAMPION_ROLE]
    if found:
        return found[0]
    created = await client.post(f"{DISCORD_API}/guilds/{guild}/roles", json={"name": CHAMPION_ROLE})
    created.raise_for_status()
    return created.json()["id"]


@transient_retry
async def crowned(token: str, guild: str, discord_id: str) -> bool:
    headers = {"Authorization": f"Bot {token}"}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, headers=headers) as client:
        role = await champion_role(client, guild)
        response = await client.put(f"{DISCORD_API}/guilds/{guild}/members/{discord_id}/roles/{role}")
    if response.status_code == httpx.codes.NOT_FOUND:
        return False
    response.raise_for_status()
    return True


def claim_crown(season: str) -> bool:
    with Session(engine) as session:
        session.add(CrownedSeason(season=season))
        try:
            session.commit()
        except IntegrityError:
            return False
    return True


def release_crown(season: str) -> None:
    with Session(engine) as session:
        session.execute(delete(CrownedSeason).where(CrownedSeason.season == season))
        session.commit()


async def crown_champion(discord: DiscordSettings, guild: str, season: str) -> None:
    with Session(engine) as session:
        champion = season_champion(session, season)
    if not claim_crown(season) or champion is None:
        return
    try:
        if not await crowned(discord.token, guild, champion.discord_id):
            logger.info(f"Seasons: the champion of {season} is not on the Discord server, so has no role")
        await announce(discord.token, champion_post(discord, season, champion))
    except BaseException:
        release_crown(season)
        raise
    logger.info(f"Season {season}: champion crowned")


def claim(week: str) -> bool:
    with Session(engine) as session:
        session.add(AnnouncedChallenge(week=week))
        try:
            session.commit()
        except IntegrityError:
            return False
    return True


def release_claim(week: str) -> None:
    with Session(engine) as session:
        session.execute(delete(AnnouncedChallenge).where(AnnouncedChallenge.week == week))
        session.commit()


async def announce_challenge(discord: DiscordSettings, challenge: Challenge) -> None:
    if not claim(challenge.week):
        return
    try:
        if challenge.previous is not None:
            await announce(discord.token, shout_out(discord, challenge.previous))
        await announce(discord.token, challenge_post(discord, challenge))
    except BaseException:
        release_claim(challenge.week)
        raise
    logger.info(f"Weekly challenge {challenge.week}: {challenge.board.title} announced")


async def check_seasons(discord: DiscordSettings | None, guild: str) -> None:
    games = (await collection()).games
    with Session(engine) as session:
        archived = archive_finished_season(session, games, utc_now())
        challenge = weekly_challenge(session, games, utc_now())
    if archived is not None:
        logger.info(f"Season {archived} archived")
    if discord is not None:
        await announce_challenge(discord, challenge)
        season = finished_season(utc_now())
        if season is not None:
            await crown_champion(discord, guild, season.name)


async def watch_seasons(discord: DiscordSettings | None, guild: str) -> None:
    while True:
        try:
            await check_seasons(discord, guild)
        except EXPECTED as error:
            logger.error(f"Seasons: the season or the weekly challenge was not updated: {error!r}")
        await asyncio.sleep(WATCH_SECONDS)
