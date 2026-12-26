import asyncio
from datetime import datetime, timedelta
from pathlib import Path

from deltalake.exceptions import DeltaError
from loguru import logger
from sqlalchemy import String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from retrospeedlab.addresses import GAMES_URL

from ...retry import transient
from ..database import Base, engine, utc_now
from ..lakehouse.lake import GAME_PLAYS, GAME_SUMMARY, rows
from ..lakehouse.serving import collection, game_runs
from ..narration.moment import Moment
from .catch_up import CATCH_UP_SECONDS, owed_short
from .desk import PromotionDesk
from .event import PromotionEvent
from .facts import lab_event, moment_events, new_game_event, weekly_event
from .spotlight import spotlight_short
from .story import story_short

RECAP_WEEKDAY = 6
RECAP_HOUR_UTC = 17
WEEK = timedelta(days=7)
NEW_GAMES_EVERY_SECONDS = 1800
LAKE_ERRORS = (DeltaError, OSError, KeyError, ValueError)


def lake_missed(what: str, error: Exception) -> None:
    if transient(error):
        logger.warning(f"Promotion: {what} were not read, the next round retries after {error!r}")
    else:
        logger.error(f"Promotion: {what} were not read: {error!r}")


class PromotedGame(Base):
    __tablename__ = "promotion_games"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True)


def next_recap(now: datetime) -> datetime:
    days = (RECAP_WEEKDAY - now.weekday()) % 7
    at = (now + timedelta(days=days)).replace(hour=RECAP_HOUR_UTC, minute=0, second=0, microsecond=0)
    return at if at > now else at + WEEK


def game_page(slug: str) -> str:
    return f"{GAMES_URL}/{slug}/"


class PromotionScout:
    def __init__(self, desk: PromotionDesk, games: Path) -> None:
        self.desk = desk
        self.games = games

    async def observe(self, previous: Moment | None, current: Moment, kind: str | None) -> None:
        for event in moment_events(previous, current, kind, self.games, game_page(current.slug)):
            self.desk.submit(event)

    async def lab_progressed(self, game: str, title: str, stamp: str, hours: float, moved: float) -> None:
        self.desk.submit(lab_event(game, title, stamp, hours, moved, game_page(game)))

    def new_games(self) -> list[PromotionEvent]:
        games = collection()
        with Session(engine) as session:
            seen = set(session.scalars(select(PromotedGame.slug)))
            fresh = [game for game in games if game.slug not in seen]
            session.add_all(PromotedGame(slug=game.slug) for game in fresh)
            session.commit()
        if not seen:
            logger.info(f"Promotion: {len(fresh)} known games are remembered without posts")
            return []
        return [new_game_event(game, game_page(game.slug)) for game in fresh]

    async def watch_new_games(self) -> None:
        while True:
            try:
                for event in await asyncio.to_thread(self.new_games):
                    self.desk.submit(event)
            except LAKE_ERRORS as error:
                lake_missed("the new games", error)
            await asyncio.sleep(NEW_GAMES_EVERY_SECONDS)

    def owed_short(self) -> PromotionEvent | None:
        versions = {game.slug: game.version for game in collection()}
        owed = owed_short(self.games, versions, utc_now())
        if owed is not None:
            return owed
        story = story_short(self.games, game_page, utc_now())
        if story is not None:
            return story
        runs = {slug: run for slug, run in game_runs().items() if slug in versions}
        return spotlight_short(runs, self.games, game_page, self.desk.engagement, utc_now())

    async def catch_up_shorts(self) -> None:
        while True:
            try:
                event = await asyncio.to_thread(self.owed_short)
                if event is not None:
                    self.desk.submit(event)
            except LAKE_ERRORS as error:
                lake_missed("the owed Shorts", error)
            await asyncio.sleep(CATCH_UP_SECONDS)

    async def recap_weekly(self) -> None:
        while True:
            at = next_recap(utc_now())
            await asyncio.sleep((at - utc_now()).total_seconds())
            try:
                week = f"{at.isocalendar().year}-W{at.isocalendar().week:02d}"
                summary, plays = await asyncio.to_thread(lambda: (rows(GAME_SUMMARY), rows(GAME_PLAYS)))
                self.desk.submit(weekly_event(week, summary, plays, f"{GAMES_URL}/"))
            except LAKE_ERRORS as error:
                lake_missed("the weekly recap facts", error)
