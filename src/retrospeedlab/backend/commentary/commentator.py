import asyncio
import math
import time
from datetime import UTC, datetime, timedelta

from loguru import logger

from ..engagement.settings import EngagementSettings
from ..engagement.variants import stream_variant
from ..narration.events import UPDATE
from ..narration.facts import facts
from ..narration.line import validated_line
from ..narration.moment import Moment, focus
from ..narration.openrouter import complete
from .chat_relay import ChatRelay
from .feed import CommentaryFeed
from .line import CommentaryLine
from .prompt import COMMENTARY_LIMIT, commentary_prompt, commentary_system

IDLE_SECONDS = 300
RECENT_LINES = 6
STALE_AFTER = timedelta(minutes=10)
COMMENTARY_STYLE = "commentary_style"


class Commentator:
    def __init__(
        self, openrouter: dict[str, str], feed: CommentaryFeed, chat: ChatRelay, engagement: EngagementSettings
    ) -> None:
        self.openrouter = openrouter
        self.engagement = engagement
        self.feed = feed
        self.chat = chat
        self.spoken_at = -math.inf
        self.focus: tuple[bool, str] | None = None

    async def observe(self, previous: Moment | None, current: Moment, kind: str | None) -> None:
        if datetime.now(UTC) - current.updated_at > STALE_AFTER:
            return
        moved = focus(current) != self.focus
        if kind is None and not moved and time.monotonic() - self.spoken_at < IDLE_SECONDS:
            return
        self.spoken_at = time.monotonic()
        said = UPDATE if kind is None else kind
        data = facts(previous, current, said)
        prompt = commentary_prompt(data, [] if moved else self.feed.texts(RECENT_LINES))
        style = await asyncio.to_thread(stream_variant, self.engagement, COMMENTARY_STYLE, datetime.now(UTC))
        written = await complete(self.openrouter, commentary_system(current.game, style), prompt)
        text = validated_line(written, data, COMMENTARY_LIMIT)
        line = CommentaryLine(at=datetime.now(UTC), kind=said, text=text)
        if moved:
            self.feed.restart(line)
        else:
            self.feed.add(line)
        self.focus = focus(current)
        logger.info(f"Commentary: {text}")
        await self.chat.relay(said, text)
