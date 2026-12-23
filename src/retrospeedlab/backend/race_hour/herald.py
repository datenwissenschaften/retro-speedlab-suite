import asyncio

from loguru import logger
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from retrospeedlab.addresses import GAMES_URL
from retrospeedlab.utm import utm_link

from ..database import engine, utc_now
from ..discord.post import UTM_SOURCE, Announcement, announce
from ..discord.settings import DiscordSettings
from ..games.collection import collection
from ..narration.facts import clock
from ..seasons.herald import EXPECTED, ai_text
from ..seasons.model import Winner
from .board import race_winner
from .model import AnnouncedRace
from .schedule import last_race_day

WATCH_SECONDS = 60
RACE_TITLE = "🏁 Race hour winner:"
CAMPAIGN = "race_hour"


def winner_post(discord: DiscordSettings, won: Winner) -> Announcement:
    beaten = won.ai_seconds is not None and won.seconds < won.ai_seconds
    verdict = "That beats the AI." if beaten else ai_text(won.ai_seconds)
    text = f"{won.name} won the race hour in {won.title} with {clock(won.seconds)}. {verdict}"
    link = utm_link(f"{GAMES_URL}/{won.game}/", UTM_SOURCE, CAMPAIGN, f"{won.week}:{won.game}")
    return Announcement(discord.announcements_channel, None, f"{RACE_TITLE} {won.name}", text, link)


def claim(day: str) -> bool:
    with Session(engine) as session:
        session.add(AnnouncedRace(day=day))
        try:
            session.commit()
        except IntegrityError:
            return False
    return True


def release_claim(day: str) -> None:
    with Session(engine) as session:
        session.execute(delete(AnnouncedRace).where(AnnouncedRace.day == day))
        session.commit()


async def check_race(discord: DiscordSettings) -> None:
    games = (await collection()).games
    with Session(engine) as session:
        won = race_winner(session, games, last_race_day(utc_now()))
    if won is None or not claim(won.week):
        return
    try:
        await announce(discord.token, winner_post(discord, won))
    except BaseException:
        release_claim(won.week)
        raise
    logger.info(f"Race hour {won.week}: {won.name} won {won.title}")


async def watch_race(discord: DiscordSettings) -> None:
    while True:
        try:
            await check_race(discord)
        except EXPECTED as error:
            logger.error(f"Race hour: the winner was not posted: {error!r}")
        await asyncio.sleep(WATCH_SECONDS)
