import re
from datetime import date
from pathlib import Path

from agentic_data_analyst import connect
from pydantic import BaseModel

from retrospeedlab.backend.seasons.picks import daily_game
from retrospeedlab.engine.collection import GAMES_COLLECTION, load_collection

GAMES = sorted(load_collection(GAMES_COLLECTION).games, key=lambda game: game.number)
RECORDS = "SELECT game, record_seconds FROM runs"


class GameShown(BaseModel):
    slug: str
    title: str
    # My record in seconds; None until I beat the game.
    record_seconds: float | None


class Starters(BaseModel):
    # The title of today's daily on the website.
    daily: str
    titles: list[str]


def records(snapshot: Path) -> dict[str, float | None]:
    with connect(snapshot) as data:
        return dict(data.execute(RECORDS).fetchall())


def place(title: str, text: str) -> int | None:
    match = re.search(rf"\b{re.escape(title)}\b", text, re.IGNORECASE)
    return None if match is None else match.start()


def named(text: str, kept: dict[str, float | None]) -> list[GameShown]:
    """The games an answer names, in the order it names them."""
    found = [(at, game) for game in GAMES if (at := place(game.title, text)) is not None]
    ordered = sorted(found, key=lambda pair: pair[0])
    return [GameShown(slug=game.slug, title=game.title, record_seconds=kept.get(game.slug)) for _, game in ordered]


def starters(today: date) -> Starters:
    return Starters(daily=daily_game(GAMES, today).title, titles=[game.title for game in GAMES])
