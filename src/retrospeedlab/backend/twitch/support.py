import asyncio
import re
from datetime import datetime
from decimal import Decimal

import httpx
from loguru import logger
from sqlalchemy.orm import Session

from ..database import engine
from ..kofi.payment import NAME_LENGTH, TWITCH_BITS, TWITCH_GIFT, TWITCH_SUB, Donation
from ..kofi.router import recorded
from ..kofi.thanks import thanks
from ..oauth.session import OAuthSession
from ..streamelements.chat import tell
from .failures import DOWN, FAILURES
from .helix import helix_client, send
from .predictions import granted_scopes
from .rewards import SUBSCRIPTIONS_PATH

CHEER = "channel.cheer"
SUBSCRIBE = "channel.subscribe"
RESUBSCRIBE = "channel.subscription.message"
GIFT = "channel.subscription.gift"
SUBSCRIPTIONS_SCOPE = "channel:read:subscriptions"
SCOPES = {
    CHEER: "bits:read",
    SUBSCRIBE: SUBSCRIPTIONS_SCOPE,
    RESUBSCRIBE: SUBSCRIPTIONS_SCOPE,
    GIFT: SUBSCRIPTIONS_SCOPE,
}
BITS = "BITS"
SUBS = "SUBS"
TIERS = {"1000": "Tier 1", "2000": "Tier 2", "3000": "Tier 3"}
CHAT_TITLE = "💜 Thank you!"
SCOPE_CHECK_SECONDS = 300
RETRY_SECONDS = 30
# shortcut: every word ending in digits counts as a cheermote (Cheer100, Kappa50), so words like level2 go too
CHEERMOTE = re.compile(r"\b[A-Za-z]+\d+\b")


def _donation(metadata: dict, event: dict, kind: str, amount: int, first: bool, message: str | None) -> Donation:
    anonymous = "is_anonymous" in event and event["is_anonymous"]
    return Donation(
        message_id=metadata["message_id"],
        transaction_id=metadata["message_id"],
        at=datetime.fromisoformat(metadata["message_timestamp"]),
        kind=kind,
        public=not anonymous,
        name=None if anonymous or event["user_name"] is None else event["user_name"][:NAME_LENGTH],
        message=message,
        amount=Decimal(amount),
        currency=BITS if kind == TWITCH_BITS else SUBS,
        subscription_payment=kind != TWITCH_BITS,
        first_payment=first,
        tier=TIERS[event["tier"]] if "tier" in event else None,
    )


def support_donation(message: dict) -> Donation | None:
    metadata, event = message["metadata"], message["payload"]["event"]
    kind = metadata["subscription_type"]
    if kind == CHEER:
        return _donation(metadata, event, TWITCH_BITS, event["bits"], False, CHEERMOTE.sub("", event["message"]))
    if kind == SUBSCRIBE:
        return None if event["is_gift"] else _donation(metadata, event, TWITCH_SUB, 1, True, None)
    if kind == RESUBSCRIBE:
        return _donation(metadata, event, TWITCH_SUB, 1, False, event["message"]["text"])
    if kind == GIFT:
        return _donation(metadata, event, TWITCH_GIFT, event["total"], False, None)
    raise LookupError(f"Twitch sent a {kind} notification nobody follows")


def stored(donation: Donation) -> bool:
    with Session(engine) as session:
        return recorded(session, donation)


class SupportFeed:
    def __init__(self, session: OAuthSession) -> None:
        self.session = session
        self.kinds = tuple(SCOPES)
        self.events: asyncio.Queue[dict] = asyncio.Queue()
        self.followed: set[str] = set()
        self.socket = ""
        self.broadcaster = ""

    async def subscribe(self, client: httpx.AsyncClient, session_id: str, broadcaster: str) -> None:
        self.socket, self.broadcaster, self.followed = session_id, broadcaster, set()
        await self._follow_granted(client)

    async def _follow_granted(self, client: httpx.AsyncClient) -> None:
        granted = set(await granted_scopes(self.session))
        for kind, scope in SCOPES.items():
            if kind in self.followed or scope not in granted:
                continue
            condition = {"broadcaster_user_id": self.broadcaster}
            transport = {"method": "websocket", "session_id": self.socket}
            body = {"type": kind, "version": "1", "condition": condition, "transport": transport}
            await send(client, "POST", SUBSCRIPTIONS_PATH, {}, body)
            self.followed.add(kind)
            logger.info(f"Twitch {kind} is followed")
        missing = sorted({scope for kind, scope in SCOPES.items() if kind not in self.followed})
        if missing:
            logger.warning(f"Twitch Bits and subs wait for the owner to sign Twitch in again with {' '.join(missing)}")

    async def watch_scopes(self) -> None:
        while True:
            await asyncio.sleep(SCOPE_CHECK_SECONDS)
            if not self.socket or self.followed == set(SCOPES):
                continue
            try:
                async with await helix_client(self.session) as client:
                    await self._follow_granted(client)
            except FAILURES as error:
                logger.error(f"Twitch Bits and subs could not be followed yet: {error!r}")

    def receive(self, message: dict) -> None:
        self.events.put_nowait(message)

    async def run(self) -> None:
        while True:
            message = await self.events.get()
            while not await self._thanked(message):
                await asyncio.sleep(RETRY_SECONDS)

    async def _thanked(self, message: dict) -> bool:
        try:
            return await self.thank(message)
        except (KeyError, LookupError, ValueError) as error:
            logger.error(f"Twitch sent a support notification the backend cannot read: {error!r}")
            return True

    async def thank(self, message: dict) -> bool:
        donation = support_donation(message)
        if donation is None:
            return True
        said = thanks(donation)
        try:
            fresh = await asyncio.to_thread(stored, donation)
        except DOWN as error:
            logger.error(f"Twitch {donation.kind} of {donation.name} waits for the database: {error!r}")
            return False
        if not fresh:
            logger.info(f"Twitch sent {donation.message_id} again")
            return True
        logger.info(f"Twitch: {'nothing to thank' if said is None else said.text}")
        if said is not None:
            await tell(f"{CHAT_TITLE} {said.text}")
        return True
