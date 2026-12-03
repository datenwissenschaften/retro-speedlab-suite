import re
from pathlib import Path
from typing import Any

import httpx
import msgspec
from loguru import logger

from retrospeedlab.backend.releases.changelog import CHANGELOG, version_notes

MIN_RATINGS = 30
BELOW_COLLECTION = 0.5
WORSE_BY = 0.25
MEAN_DIGITS = 2
TIMEOUT_SECONDS = 30.0
CATEGORIES = ("gameplay", "graphics", "sound", "controls", "fun")
RATINGS_NOTE = re.compile(r"Ratings: (\w+)")
SUITE_GAMES = Path("src", "retrospeedlab", "games")


class VersionRatings(msgspec.Struct, frozen=True):
    version: str
    ratings: int
    means: dict[str, float]


class ServedGame(msgspec.Struct, frozen=True):
    slug: str
    version: str


def read(client: httpx.Client, path: str, shape: type[Any]) -> Any:
    response = client.get(path)
    response.raise_for_status()
    return msgspec.json.decode(response.content, type=shape)


def improved(games: Path, slug: str, version: str) -> str | None:
    notes = version_notes((games / slug / CHANGELOG).read_text(encoding="utf-8"), version)
    named = [found[1] for note in notes if (found := RATINGS_NOTE.match(note)) is not None]
    if len(named) > 1 or not {word.lower() for word in named} <= set(CATEGORIES):
        raise ValueError(f"{slug} {version} names the ratings categories {named}, not one of {CATEGORIES}")
    return named[0].lower() if named else None


def collection_means(current: list[VersionRatings]) -> dict[str, float]:
    total = sum(rated.ratings for rated in current)
    return {
        category: sum(rated.means[category] * rated.ratings for rated in current) / total for category in CATEGORIES
    }


def improvement(slug: str, current: VersionRatings, collection: dict[str, float]) -> dict[str, Any] | None:
    weakest = min(CATEGORIES, key=lambda category: current.means[category])
    mean = current.means[weakest]
    if current.ratings < MIN_RATINGS or collection[weakest] - mean < BELOW_COLLECTION:
        return None
    shown = round(collection[weakest], MEAN_DIGITS)
    return {
        "game": slug,
        "task": "improve",
        "category": weakest,
        "mean": mean,
        "collection": shown,
        "ratings": current.ratings,
    }


def restoring(slug: str, category: str, current: VersionRatings, before: VersionRatings) -> dict[str, Any] | None:
    if before.ratings < MIN_RATINGS or before.means[category] - current.means[category] < WORSE_BY:
        return None
    was = before.means[category]
    return {
        "game": slug,
        "task": "restore",
        "category": category,
        "mean": current.means[category],
        "before": before.version,
        "was": was,
    }


def game_task(
    slug: str,
    category: str | None,
    versions: list[VersionRatings],
    current: VersionRatings | None,
    collection: dict[str, float],
) -> dict[str, Any] | None:
    if current is None:
        return None
    if category is None:
        return improvement(slug, current, collection)
    if current.ratings < MIN_RATINGS:
        return None
    position = versions.index(current)
    restore = None if position == 0 else restoring(slug, category, current, versions[position - 1])
    return improvement(slug, current, collection) if restore is None else restore


def served_ratings(versions: list[VersionRatings], version: str) -> VersionRatings | None:
    return next((rated for rated in versions if rated.version == version), None)


def rating_tasks(api: str, games: Path) -> list[dict[str, Any]]:
    try:
        with httpx.Client(base_url=api, timeout=TIMEOUT_SECONDS) as client:
            served = read(client, "/games", list[ServedGame])
            rated = {game.slug: read(client, f"/games/{game.slug}/ratings", list[VersionRatings]) for game in served}
    except httpx.HTTPError as error:
        logger.warning(f"The ratings could not be read: {error!r}")
        return [{"unavailable": f"The ratings could not be read: {error!r}"}]
    current = {game.slug: served_ratings(rated[game.slug], game.version) for game in served}
    counted = [found for found in current.values() if found is not None]
    if not counted:
        return []
    collection = collection_means(counted)
    tasks = [
        game_task(game.slug, improved(games, game.slug, game.version), rated[game.slug], current[game.slug], collection)
        for game in served
    ]
    return [task for task in tasks if task is not None]
