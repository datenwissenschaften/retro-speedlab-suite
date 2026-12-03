from datetime import date
from pathlib import Path

import msgspec
import yaml

from retrospeedlab.engine.cartridge import CARTRIDGE_MODULE
from retrospeedlab.engine.sources import collection_package

COLLECTION_FILE = "collection.yaml"
DEMO_COLLECTION = Path(__file__).parent / "demo"
GAMES_COLLECTION = Path(__file__).parents[1] / "games"


class CollectionGame(msgspec.Struct, frozen=True):
    number: int
    slug: str
    title: str
    version: str
    released: date
    genre: str
    pitch: str
    controls: dict[str, str]


class Collection(msgspec.Struct, frozen=True):
    title: str
    games: list[CollectionGame]


def load_collection(directory: Path) -> Collection:
    path = directory / COLLECTION_FILE
    if not path.is_file():
        raise FileNotFoundError(f"The collection {directory} has no {COLLECTION_FILE}")
    return msgspec.convert(yaml.safe_load(path.read_text(encoding="utf-8")), type=Collection)


def listed(collection: Collection, slug: str) -> CollectionGame:
    found = [game for game in collection.games if game.slug == slug]
    if len(found) != 1:
        raise LookupError(f"{collection.title} lists {len(found)} games named {slug}, not one")
    return found[0]


def cartridge_name(collection: Path, slug: str) -> str:
    return f"{collection_package(collection)}.{slug}.{CARTRIDGE_MODULE}"
