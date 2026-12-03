import re
from typing import Annotated

from fastapi import Depends, HTTPException, status

from retrospeedlab.engine.collection import GAMES_COLLECTION

from ..live.speedrun import Speedrun
from ..tech_stack.collection import CollectionFile, read_collection
from ..tech_stack.model import CollectionGame

SEMVER = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
COLLECTION = read_collection(GAMES_COLLECTION)


async def collection() -> CollectionFile:
    return COLLECTION


async def known_game(slug: str) -> CollectionGame:
    games = {game.slug: game for game in (await collection()).games}
    if slug not in games:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No RetroSpeedLab24 game is called {slug}")
    return games[slug]


async def collection_slug(slug: str) -> str:
    if slug not in {game.slug for game in (await collection()).games}:
        detail = f"The run names {slug!r}, which is no RetroSpeedLab24 game"
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)
    return slug


def semver(version: str) -> tuple[int, int, int]:
    matched = SEMVER.fullmatch(version)
    if matched is None:
        raise ValueError(f"The game version {version!r} is not MAJOR.MINOR.PATCH")
    return int(matched[1]), int(matched[2]), int(matched[3])


def major(version: str) -> int:
    return semver(version)[0]


def board_line(version: str) -> str:
    first, second, _ = semver(version)
    return f"{first}.{second}"


def keeps_board(version: str) -> bool:
    return semver(version)[2] > 0


def current_run(speedrun: Speedrun | None, game: CollectionGame) -> Speedrun | None:
    if speedrun is None or major(speedrun.game.version) != major(game.version):
        return None
    return speedrun


KnownGame = Annotated[CollectionGame, Depends(known_game)]
