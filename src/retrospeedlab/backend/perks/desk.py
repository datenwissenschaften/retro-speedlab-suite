import asyncio
from collections.abc import Awaitable, Callable, Coroutine
from datetime import datetime

import httpx
from fastapi import HTTPException
from loguru import logger

from ..database import utc_now
from ..streamelements.chat import tell
from ..twitch.failures import DOWN, FAILURES
from ..twitch.redemptions import RedemptionFeed, serve
from ..twitch.rewards import CANCELED, FULFILLED, Reward
from .redemption import Redemption, Rejected, read_redemption

Apply = Callable[[Redemption, datetime], Awaitable[str]]
APPLY_FAILURES = (httpx.HTTPError, HTTPException, KeyError)


class PerkDesk:
    def __init__(self, feed: RedemptionFeed, perks: dict[Reward, Apply]) -> None:
        self.feed = feed
        self.perks = {reward.title: apply for reward, apply in perks.items()}
        self.board_lock = asyncio.Lock()

    def runs(self) -> list[Coroutine[None, None, None]]:
        return [self.serve(title) for title in self.perks]

    async def serve(self, title: str) -> None:
        await serve(self.feed, title, lambda event: self.settle(read_redemption(event)))

    async def settle(self, redemption: Redemption) -> None:
        async with self.board_lock:
            try:
                status = FULFILLED if await self.apply(redemption) else CANCELED
            except DOWN as error:
                logger.error(f"{redemption.reward} of {redemption.viewer} is tried again later: {error!r}")
                self.feed.release(redemption.id)
                return
        try:
            await self.feed.close(redemption.reward, redemption.id, status)
        except FAILURES as error:
            logger.error(f"{redemption.reward} could not close the redemption of {redemption.viewer}: {error!r}")

    async def apply(self, redemption: Redemption) -> bool:
        try:
            line = await self.perks[redemption.reward](redemption, utc_now())
        except Rejected as reason:
            logger.info(f"{redemption.reward} of {redemption.viewer} is refunded: {reason}")
            await tell(f"@{redemption.viewer} {redemption.reward}: {reason} Your points are back.")
            return False
        except APPLY_FAILURES as error:
            logger.error(f"{redemption.reward} of {redemption.viewer} failed and is refunded: {error!r}")
            await tell(f"@{redemption.viewer} {redemption.reward} did not work this time. Your points are back.")
            return False
        logger.info(f"{redemption.reward} of {redemption.viewer} is on stream")
        await tell(f"@{redemption.viewer} {line}")
        return True
