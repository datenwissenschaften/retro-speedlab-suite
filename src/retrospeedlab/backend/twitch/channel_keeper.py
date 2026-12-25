import asyncio
import math
import time
from dataclasses import dataclass
from datetime import datetime

import httpx
from loguru import logger
from sqlalchemy.orm import Session

from ..database import engine, utc_now
from ..engagement.assignment import period_of
from ..engagement.exposures import Exposure, keep
from ..engagement.featured import FeaturedAnswer, featured
from ..engagement.settings import EngagementSettings
from ..narration.moment import Moment
from ..oauth.session import OAuthSession
from .helix import broadcaster_id, category_id, helix_client, update_bio, update_channel
from .profile import CATEGORY, CHANNEL_ARMS, channel_bio, channel_tags, channel_title
from .raid import raid_next_door
from .schedule import keep_schedule

RETRY_SECONDS = 300
UNAUTHORIZED = 401
TWITCH_CHANNEL = "twitch_channel"


@dataclass(frozen=True, slots=True)
class Shown:
    pick: FeaturedAnswer
    game: str
    started_at: datetime


class ChannelKeeper:
    def __init__(self, session: OAuthSession, engagement: EngagementSettings) -> None:
        self.session = session
        self.engagement = engagement
        self.applied: tuple[str, str, str] | None = None
        self.shown: Shown | None = None
        self.scheduled = False
        self.tried_at = -math.inf

    async def observe(self, previous: Moment | None, current: Moment, kind: str | None) -> None:
        game = (current.game, current.collection, current.category)
        if game == self.applied or time.monotonic() - self.tried_at < RETRY_SECONDS:
            return
        self.tried_at = time.monotonic()
        now = utc_now()
        pick = await asyncio.to_thread(
            featured, self.engagement, TWITCH_CHANNEL, list(CHANNEL_ARMS), period_of(now), now
        )
        try:
            await self._apply(current, pick, self.applied is not None)
        except httpx.HTTPStatusError as error:
            if error.response.status_code == UNAUTHORIZED:
                self.session.forget()
            raise
        self._expose(now)
        self.applied = game
        self.shown = Shown(pick, current.slug, now)

    async def _apply(self, current: Moment, pick: FeaturedAnswer, block_ended: bool) -> None:
        arm = CHANNEL_ARMS[pick.featured]
        title = channel_title(arm.title, current.game, current.collection)
        async with await helix_client(self.session) as client:
            broadcaster = await broadcaster_id(client)
            game_id = await category_id(client, CATEGORY)
            await update_channel(client, broadcaster, title, game_id, channel_tags(current.collection, arm.tags))
            await update_bio(client, channel_bio(current.game, current.category))
            if not self.scheduled:
                self.scheduled = await keep_schedule(self.session, client, broadcaster, game_id, utc_now())
            if block_ended:
                await raid_next_door(self.session, client, broadcaster, game_id)
        logger.info(f"Twitch shows {title!r} in {CATEGORY} ({pick.mode}: {pick.reason})")

    def _expose(self, now: datetime) -> None:
        if self.shown is None:
            return
        exposure = Exposure(
            surface=TWITCH_CHANNEL,
            item=self.shown.pick.featured,
            game=self.shown.game,
            arm=self.shown.pick.mode,
            started_at=self.shown.started_at,
            ended_at=now,
            variants={},
        )
        with Session(engine) as session:
            keep(session, self.engagement, exposure)
