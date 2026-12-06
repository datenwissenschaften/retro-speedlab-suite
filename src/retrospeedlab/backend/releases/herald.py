import asyncio

import httpx
from loguru import logger
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from retrospeedlab.utm import utm_link

from ..database import engine, utc_now
from ..discord.post import UTM_SOURCE, announce
from ..discord.settings import DiscordSettings
from ..games.collection import collection
from ..tech_stack.model import CollectionGame
from .changelog import read_notes
from .model import AnnouncedRelease, Release, release_announcement

WATCH_SECONDS = 600
RECENT_RELEASES = 10
EXPECTED = (httpx.HTTPError, SQLAlchemyError, ValueError)
CAMPAIGN = "release"


def fresh_releases(games: list[CollectionGame]) -> list[tuple[CollectionGame, bool]]:
    with Session(engine) as session:
        announced = {
            (slug, version)
            for slug, version in session.execute(select(AnnouncedRelease.slug, AnnouncedRelease.version))
        }
        if announced:
            slugs = {slug for slug, _ in announced}
            return [(game, game.slug not in slugs) for game in games if (game.slug, game.version) not in announced]
        session.add_all(AnnouncedRelease(slug=game.slug, version=game.version) for game in games)
        session.commit()
    logger.info(f"Releases: the {len(games)} live versions are remembered without posts")
    return []


def claim(game: CollectionGame) -> bool:
    with Session(engine) as session:
        session.add(AnnouncedRelease(slug=game.slug, version=game.version))
        try:
            session.commit()
        except IntegrityError:
            return False
    return True


def release_claim(game: CollectionGame) -> None:
    with Session(engine) as session:
        session.execute(
            delete(AnnouncedRelease).where(AnnouncedRelease.slug == game.slug, AnnouncedRelease.version == game.version)
        )
        session.commit()


class ReleaseHerald:
    def __init__(self, discord: DiscordSettings | None, games_url: str) -> None:
        self.discord = discord
        self.games_url = games_url
        self.recent: list[Release] = []

    async def announce(self, game: CollectionGame, new_game: bool) -> None:
        notes = read_notes(game.slug, game.version)
        if not claim(game):
            logger.info(f"Releases: {game.title} {game.version} is already announced")
            return
        try:
            await self.post(game, notes, new_game)
        except BaseException:
            release_claim(game)
            raise

    async def post(self, game: CollectionGame, notes: list[str], new_game: bool) -> None:
        release = Release(
            slug=game.slug,
            title=game.title,
            version=game.version,
            pitch=game.pitch,
            notes=notes,
            new_game=new_game,
            at=utc_now(),
        )
        if self.discord is not None:
            link = utm_link(f"{self.games_url}/{game.slug}/", UTM_SOURCE, CAMPAIGN, f"{game.slug}:{game.version}")
            await announce(self.discord.token, release_announcement(self.discord.announcements_channel, release, link))
        self.recent = [release, *self.recent][:RECENT_RELEASES]
        logger.info(f"Release announced: {game.title} {game.version}")

    async def check(self) -> None:
        for game, new_game in await asyncio.to_thread(fresh_releases, (await collection()).games):
            await self.announce(game, new_game)

    async def watch(self) -> None:
        while True:
            try:
                await self.check()
            except EXPECTED as error:
                logger.error(f"Releases: the new versions were not announced: {error!r}")
            await asyncio.sleep(WATCH_SECONDS)
