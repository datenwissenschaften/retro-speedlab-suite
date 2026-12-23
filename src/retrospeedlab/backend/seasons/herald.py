import asyncio

import httpx
from fastapi import HTTPException
from loguru import logger
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from retrospeedlab.addresses import GAMES_URL, WWW_URL
from retrospeedlab.utm import utm_link

from ..database import engine, utc_now
from ..discord.post import UTM_SOURCE, Announcement, announce
from ..discord.settings import DiscordSettings
from ..games.collection import collection
from ..narration.facts import clock
from .archive import archive_finished_season
from .challenge import weekly_challenge
from .model import AnnouncedChallenge, Challenge, Winner

WATCH_SECONDS = 600
EXPECTED = (httpx.HTTPError, HTTPException, SQLAlchemyError, ValueError)
CHALLENGE, WINNER = "challenge", "winner"
CHALLENGE_TITLE = "🎯 Weekly challenge:"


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


async def check_seasons(discord: DiscordSettings | None) -> None:
    games = (await collection()).games
    with Session(engine) as session:
        archived = archive_finished_season(session, games, utc_now())
        challenge = weekly_challenge(session, games, utc_now())
    if archived is not None:
        logger.info(f"Season {archived} archived")
    if discord is not None:
        await announce_challenge(discord, challenge)


async def watch_seasons(discord: DiscordSettings | None) -> None:
    while True:
        try:
            await check_seasons(discord)
        except EXPECTED as error:
            logger.error(f"Seasons: the season or the weekly challenge was not updated: {error!r}")
        await asyncio.sleep(WATCH_SECONDS)
