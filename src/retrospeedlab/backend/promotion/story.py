from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.engine.collection import GAMES_COLLECTION, CollectionGame, listed, load_collection

from ..database import engine
from ..games.collection import major
from ..games.story import has_intro, intro_seconds
from ..games.videos import STORY_VIDEO, shelf_directory
from .copy import ShortCopy, ShortVariant
from .event import STORY, Footage, PromotionEvent
from .facts import ORIGINAL
from .spotlight import SpotlitLevel, quiet

INTRO_FACT = "The video: the game's intro cutscene with its music, as a player sees it after pressing START"


def story_copy(game: CollectionGame) -> ShortCopy:
    variants = [
        ShortVariant(title=game.hook, hook=f"Meet {game.hero}, room {game.number}"),
        ShortVariant(
            title=f"Room {game.number} of my lab: {game.hero}'s story · {game.title}", hook=f"Why {game.hero} runs"
        ),
    ]
    description = (
        f"{game.story} {game.hook} {game.title} is one of the 24 original RetroSpeedLab24 games."
        " Watch the intro, then race me, free in your browser."
    )
    # the cutscene types its own captions, so the run captions stay empty
    return ShortCopy(variants=variants, description=description, start="", chase="", finish="")


def story_copy_of(slug: str) -> ShortCopy:
    return story_copy(listed(load_collection(GAMES_COLLECTION), slug))


def story_event(game: CollectionGame, games: Path, link: str) -> PromotionEvent:
    facts = [
        f"Game: {game.title}, {ORIGINAL}",
        f"Hero: {game.hero}, who lives in room {game.number} of the lab",
        f"Story: {game.story}",
        f"Narrator line: {game.hook}",
        INTRO_FACT,
    ]
    video = shelf_directory(games, game.slug, game.version) / STORY_VIDEO
    footage = Footage(video, intro_seconds(game.slug), 0.0, False, game.title, None)
    return PromotionEvent(f"{STORY}:{game.slug}:{major(game.version)}", STORY, game.slug, facts, link, footage)


def story_short(games: Path, page: Callable[[str], str], now: datetime) -> PromotionEvent | None:
    told = [game for game in load_collection(GAMES_COLLECTION).games if has_intro(game.slug)]
    with Session(engine) as session:
        if not quiet(session, now):
            return None
        tried = set(session.scalars(select(SpotlitLevel.event)))
        for game in told:
            event = story_event(game, games, page(game.slug))
            if event.key in tried or event.footage is None or not event.footage.video.is_file():
                continue
            # tried once, like a spotlight, so a Short that fails is never rendered again on every look
            session.add(SpotlitLevel(event=event.key))
            session.commit()
            logger.info(f"Promotion: {event.key} gets a story Short on a day without records")
            return event
    return None
