from typing import Literal

import httpx
from loguru import logger
from pydantic import BaseModel, ConfigDict, ValidationError

FEATURED_PATH = "/engagement/featured"
FEATURED_SECONDS = 5.0
FIXED = "fixed"
PICKED = "picked"
SERENDIPITY = "serendipity"


class FeaturedAnswer(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    mode: Literal["fixed", "adaptive", "holdout"]
    reason: str
    featured: str
    serendipity: bool


def featured_client(backend: str) -> httpx.Client:
    return httpx.Client(base_url=backend, timeout=FEATURED_SECONDS)


def featured_game(client: httpx.Client, games: list[str]) -> str:
    try:
        response = client.get(FEATURED_PATH, params={"games": games})
        response.raise_for_status()
        answer = FeaturedAnswer.model_validate_json(response.content)
    except (httpx.HTTPError, ValidationError) as error:
        return featuring(games[0], FIXED, f"ranking unavailable: {error}")
    if answer.mode == FIXED:
        return featuring(games[0], FIXED, answer.reason)
    if answer.featured not in games:
        return featuring(games[0], FIXED, f"{answer.featured} is not in the turn")
    picked = SERENDIPITY if answer.serendipity else PICKED
    return featuring(answer.featured, f"{answer.mode}, {picked}", answer.reason)


def featuring(game: str, mode: str, reason: str) -> str:
    logger.info(f"Featuring {game}: {mode} ({reason})")
    return game
