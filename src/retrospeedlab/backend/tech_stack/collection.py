from pathlib import Path

import msgspec
from pydantic import BaseModel

from retrospeedlab.engine.collection import load_collection

from .model import CollectionGame


class CollectionFile(BaseModel):
    title: str
    games: list[CollectionGame]


def read_collection(directory: Path) -> CollectionFile:
    collection = CollectionFile.model_validate(msgspec.to_builtins(load_collection(directory)))
    return CollectionFile(title=collection.title, games=sorted(collection.games, key=lambda game: game.number))
