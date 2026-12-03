import math
import time

import httpx
from loguru import logger

from ..narration.events import FASTER, LAB_FINISHED, LAB_STARTED, LEVEL, SEGMENT, STUCK, WON
from ..streamelements.chat import say

NOTABLE = frozenset({SEGMENT, FASTER, LEVEL, STUCK, LAB_STARTED, LAB_FINISHED, WON})
MIN_INTERVAL_SECONDS = 120


class ChatRelay:
    def __init__(self) -> None:
        self.said_at = -math.inf

    async def relay(self, kind: str, text: str) -> None:
        if kind not in NOTABLE or time.monotonic() - self.said_at < MIN_INTERVAL_SECONDS:
            return
        self.said_at = time.monotonic()
        try:
            await say(text)
        except httpx.HTTPError as error:
            logger.error(f"The StreamElements bot did not post to the chat: {error!r}")
            return
        logger.info(f"Chat: {text}")
