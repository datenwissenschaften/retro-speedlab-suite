import math
import time
from http import HTTPStatus

import httpx
from loguru import logger

from ..discord.post import post
from ..discord.settings import DiscordSettings
from ..narration.events import WON
from ..narration.moment import Moment, level_records
from ..oauth.session import OAuthSession
from ..streamelements.chat import say
from .helix import broadcaster_id, helix_client, send

CLIP_URL = "https://clips.twitch.tv/"
MIN_INTERVAL_SECONDS = 600
FULL_RUN = "Full run"


def clipped_parts(previous: Moment | None, current: Moment, kind: str | None) -> dict[str, str]:
    if kind == WON:
        return {FULL_RUN: f"🎉 {current.game} beaten"}
    if previous is None:
        return {}
    before, now = previous.level_seconds, current.level_seconds
    return {
        level: f"🏆 {level} beaten" if level not in before else f"⚡ {level} {before[level] - now[level]:.2f} s faster"
        for level in level_records(previous, current)
    }


async def create_clip(session: OAuthSession) -> str | None:
    async with await helix_client(session) as client:
        broadcaster = await broadcaster_id(client)
        try:
            created = await send(client, "POST", "/clips", {"broadcaster_id": broadcaster}, None)
        except httpx.HTTPStatusError as error:
            if error.response.status_code != HTTPStatus.NOT_FOUND:
                raise
            logger.warning(f"Twitch rejected clip creation for broadcaster {broadcaster} with 404")
            return None
    return CLIP_URL + created.json()["data"][0]["id"]


class ClipMaker:
    def __init__(self, session: OAuthSession, discord: DiscordSettings | None) -> None:
        self.session = session
        self.discord = discord
        self.clipped_at = -math.inf
        self.pending: dict[str, str] = {}

    async def observe(self, previous: Moment | None, current: Moment, kind: str | None) -> None:
        for part, headline in clipped_parts(previous, current, kind).items():
            self.pending[part] = headline
            logger.info(f"Twitch clip waits for the stream to show the end of {part}: {headline}")

    async def shown(self, part: str) -> None:
        if part not in self.pending or time.monotonic() - self.clipped_at < MIN_INTERVAL_SECONDS:
            return
        headline = self.pending.pop(part)
        self.clipped_at = time.monotonic()
        url = await create_clip(self.session)
        if url is None:
            return
        await say(f"🎬 Clipped: {headline} {url}")
        if self.discord is not None:
            await post(self.discord.token, self.discord.clips_channel, {"content": f"🎬 {headline}\n{url}"})
        logger.info(f"Twitch clip {url}: {headline}")
