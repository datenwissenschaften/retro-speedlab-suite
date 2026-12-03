import math
import time

import httpx
from loguru import logger

from ..narration.moment import Moment
from ..oauth.session import OAuthSession
from .helix import broadcaster_id, helix_client, send

RETRY_SECONDS = 300
OPEN_CHAT = {
    "follower_mode": False,
    "slow_mode": False,
    "unique_chat_mode": False,
    "emote_mode": False,
    "subscriber_mode": False,
    "non_moderator_chat_delay": False,
}
AUTOMOD = {
    "aggression": 2,
    "bullying": 2,
    "disability": 4,
    "misogyny": 4,
    "race_ethnicity_or_religion": 4,
    "sex_based_terms": 4,
    "sexuality_sex_based_terms": 4,
    "swearing": 0,
}
BLOCKED_TERMS = (
    "free nitro",
    "discord.gift",
    "cheap viewers",
    "best viewers",
    "followers on",
    "streamboo",
    "dogehype",
    "nezhna",
)
MODERATORS = ("streamelements", "sery_bot")


def missing(wanted: tuple[str, ...], present: set[str]) -> list[str]:
    return [item for item in wanted if item.lower() not in present]


async def block_terms(client: httpx.AsyncClient, ids: dict[str, str]) -> None:
    listed = (await send(client, "GET", "/moderation/blocked_terms", {**ids, "first": 100}, None)).json()["data"]
    for term in missing(BLOCKED_TERMS, {entry["text"].lower() for entry in listed}):
        await send(client, "POST", "/moderation/blocked_terms", ids, {"text": term})


async def add_moderators(client: httpx.AsyncClient, broadcaster: str) -> None:
    users = (await send(client, "GET", "/users", {"login": list(MODERATORS)}, None)).json()["data"]
    listed = (await send(client, "GET", "/moderation/moderators", {"broadcaster_id": broadcaster}, None)).json()
    absent = missing(MODERATORS, {moderator["user_login"] for moderator in listed["data"]})
    for user in users:
        if user["login"] in absent:
            params = {"broadcaster_id": broadcaster, "user_id": user["id"]}
            await send(client, "POST", "/moderation/moderators", params, None)


class ChatGuard:
    def __init__(self, session: OAuthSession) -> None:
        self.session = session
        self.applied = False
        self.tried_at = -math.inf

    async def observe(self, previous: Moment | None, current: Moment, kind: str | None) -> None:
        if self.applied or time.monotonic() - self.tried_at < RETRY_SECONDS:
            return
        self.tried_at = time.monotonic()
        async with await helix_client(self.session) as client:
            broadcaster = await broadcaster_id(client)
            ids = {"broadcaster_id": broadcaster, "moderator_id": broadcaster}
            await send(client, "PATCH", "/chat/settings", ids, OPEN_CHAT)
            await send(client, "PUT", "/moderation/automod/settings", ids, AUTOMOD)
            await block_terms(client, ids)
            await add_moderators(client, broadcaster)
        self.applied = True
        logger.info("Twitch chat is open, AutoMod guards it and the bots moderate")
