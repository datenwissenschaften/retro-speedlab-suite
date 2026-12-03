import asyncio
from datetime import datetime
from textwrap import shorten

from loguru import logger

from ..database import utc_now
from ..games.collection import collection
from ..oauth.session import OAuthSession
from ..twitch.failures import FAILURES
from ..twitch.helix import broadcaster_id, helix_client
from ..twitch.rewards import reward_id, update_reward
from .game_pick import searched_slugs
from .rewards import PICK_GAME

PROMPT_LIMIT = 200
CHECK_SECONDS = 60
ELLIPSIS = "…"


def pick_prompt(titles: list[str]) -> str:
    if not titles:
        return PICK_GAME.prompt
    games = ", ".join(titles)
    line = f"For 10 minutes the stream shows the game you type; its search never changes. Searched now: {games}"
    return shorten(line, PROMPT_LIMIT, placeholder=ELLIPSIS)


async def searched_titles(now: datetime) -> list[str]:
    searched = searched_slugs(now)
    return [game.title for game in (await collection()).games if game.slug in searched]


class PickPrompt:
    def __init__(self, twitch: OAuthSession) -> None:
        self.twitch = twitch
        self.shown = ""

    async def run(self) -> None:
        while True:
            try:
                await self.update(utc_now())
            except FAILURES as error:
                logger.error(f"The {PICK_GAME.title} prompt could not follow the searched games: {error!r}")
            await asyncio.sleep(CHECK_SECONDS)

    async def update(self, now: datetime) -> None:
        prompt = pick_prompt(await searched_titles(now))
        if prompt == self.shown:
            return
        async with await helix_client(self.twitch) as client:
            broadcaster = await broadcaster_id(client)
            reward = await reward_id(client, broadcaster, PICK_GAME)
            await update_reward(client, broadcaster, reward, {"prompt": prompt})
        self.shown = prompt
        logger.info(f"{PICK_GAME.title} prompt: {prompt}")
