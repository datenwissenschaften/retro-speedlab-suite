import asyncio
import math
import time

import httpx
from loguru import logger

from retrospeedlab.experiments import EXPERIMENTS

from ..database import utc_now
from ..engagement.settings import EngagementSettings
from ..engagement.variants import stream_variant
from ..narration.events import START
from ..narration.facts import facts
from ..narration.line import validated_line
from ..narration.moment import Moment
from ..narration.openrouter import complete
from ..oauth.session import OAuthSession
from .channels import set_title
from .title_prompt import title_prompt, title_system
from .titles import TITLE_LIMIT, template_title

MIN_INTERVAL_SECONDS = 300
TITLE_STYLE = "title_style"


class TitleKeeper:
    def __init__(
        self,
        session: OAuthSession,
        channel_ids: tuple[int, ...],
        openrouter: dict[str, str] | None,
        engagement: EngagementSettings,
    ) -> None:
        self.session = session
        self.channel_ids = channel_ids
        self.openrouter = openrouter
        self.engagement = engagement
        self.pending: tuple[Moment | None, str] | None = None
        self.sent_at = -math.inf
        self.title = ""
        self.style = EXPERIMENTS[TITLE_STYLE].control
        self.rotation = 0

    async def observe(self, previous: Moment | None, current: Moment, kind: str | None) -> None:
        style = await asyncio.to_thread(stream_variant, self.engagement, TITLE_STYLE, utc_now())
        if kind is not None:
            self.pending = (previous, kind)
        elif style != self.style and self.pending is None:
            self.pending = (previous, START)
        if self.pending is None or time.monotonic() - self.sent_at < MIN_INTERVAL_SECONDS:
            return
        before, happened = self.pending
        self.sent_at = time.monotonic()
        self.style = style
        title = await self.compose(before, current, happened)
        self.rotation += 1
        if title != self.title:
            await set_title(self.session, self.channel_ids, title)
            self.title = title
        self.pending = None

    async def compose(self, previous: Moment | None, current: Moment, kind: str) -> str:
        fallback = template_title(current, None if kind == START else kind, self.rotation, self.style)
        if self.openrouter is None:
            return fallback
        data = facts(previous, current, kind)
        try:
            written = await complete(
                self.openrouter,
                title_system(current.game, self.style),
                title_prompt(data, self.title if self.title else fallback),
            )
            return validated_line(written, data, TITLE_LIMIT)
        except (httpx.HTTPError, ValueError, KeyError) as error:
            logger.warning(f"The stream title falls back to a template: {error}")
            return fallback
