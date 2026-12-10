import asyncio
import json
import math
import time
from collections.abc import Awaitable, Callable

from loguru import logger
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed

from ..oauth.session import OAuthSession
from .chat_bridge import ChatBridge
from .failures import FAILURES
from .helix import broadcaster_id, helix_client
from .rewards import (
    REDEMPTION_EVENT,
    Reward,
    close_redemption,
    reward_id,
    subscribe_redemptions,
    unfulfilled_redemptions,
)
from .support import SupportFeed

EVENTSUB_URL = "wss://eventsub.wss.twitch.tv/ws"
WELCOME_SECONDS = 10
KEEPALIVE_MARGIN_SECONDS = 5
FIRST_RETRY_SECONDS = 5
LAST_RETRY_SECONDS = 300
SWEEP_SECONDS = 120
NOTIFICATION = "notification"
RECONNECT = "session_reconnect"
REVOCATION = "revocation"
INVALID_RECONNECT = 4007


def expected_drop(error: BaseException) -> bool:
    if isinstance(error, TimeoutError):
        return True
    if isinstance(error, ConnectionClosed):
        return error.rcvd is None or error.rcvd.code != INVALID_RECONNECT
    return False


async def welcomed(url: str) -> tuple[ClientConnection, dict]:
    socket = await connect(url)
    try:
        return socket, json.loads(await asyncio.wait_for(socket.recv(), WELCOME_SECONDS))["payload"]["session"]
    except BaseException:
        await socket.close()
        raise


class RedemptionFeed:
    def __init__(
        self, session: OAuthSession, rewards: tuple[Reward, ...], feeds: tuple[SupportFeed | ChatBridge, ...]
    ) -> None:
        self.session = session
        self.rewards = rewards
        self.feeds = feeds
        self.routes = {kind: feed for feed in feeds for kind in feed.kinds}
        self.events: dict[str, asyncio.Queue[dict]] = {reward.title: asyncio.Queue() for reward in rewards}
        self.taken: set[str] = set()
        self.broadcaster = ""
        self.reward_ids: dict[str, str] = {}
        self.retry_seconds = FIRST_RETRY_SECONDS
        self.swept_at = -math.inf

    async def run(self) -> None:
        while True:
            try:
                await self._follow()
            except FAILURES as error:
                report = logger.warning if expected_drop(error) else logger.error
                report(f"Channel point redemptions lost Twitch EventSub, again in {self.retry_seconds} s: {error!r}")
            await asyncio.sleep(self.retry_seconds)
            self.retry_seconds = min(self.retry_seconds * 2, LAST_RETRY_SECONDS)

    async def _follow(self) -> None:
        await self._find_rewards()
        socket, session = await welcomed(EVENTSUB_URL)
        try:
            await self._subscribe(session["id"])
            await self._sweep()
            self.retry_seconds = FIRST_RETRY_SECONDS
            timeout = session["keepalive_timeout_seconds"] + KEEPALIVE_MARGIN_SECONDS
            while True:
                successor, moved = await welcomed(await self._relay(socket, timeout))
                for feed in self.feeds:
                    feed.socket = moved["id"]
                await socket.close()
                socket = successor
        finally:
            await socket.close()

    async def _find_rewards(self) -> None:
        async with await helix_client(self.session) as client:
            self.broadcaster = await broadcaster_id(client)
            self.reward_ids = {
                reward.title: await reward_id(client, self.broadcaster, reward) for reward in self.rewards
            }

    async def _subscribe(self, session_id: str) -> None:
        async with await helix_client(self.session) as client:
            for reward in self.reward_ids.values():
                await subscribe_redemptions(client, session_id, self.broadcaster, reward)
            for feed in self.feeds:
                await feed.subscribe(client, session_id, self.broadcaster)
        logger.info(f"Twitch redemptions of {', '.join(self.reward_ids)} are followed")

    async def _sweep(self) -> None:
        async with await helix_client(self.session) as client:
            for reward in self.reward_ids.values():
                for event in await unfulfilled_redemptions(client, self.broadcaster, reward):
                    self.take(event)
        self.swept_at = time.monotonic()

    async def _relay(self, socket: ClientConnection, timeout: float) -> str:
        while True:
            if time.monotonic() - self.swept_at > SWEEP_SECONDS:
                await self._sweep()
            reconnect_url = self.receive(json.loads(await asyncio.wait_for(socket.recv(), timeout)))
            if reconnect_url is not None:
                return reconnect_url

    def receive(self, message: dict) -> str | None:
        kind = message["metadata"]["message_type"]
        if kind == RECONNECT:
            return message["payload"]["session"]["reconnect_url"]
        if kind == REVOCATION:
            raise LookupError(f"Twitch revoked the redemption subscription: {message['payload']['subscription']}")
        if kind == NOTIFICATION and message["metadata"]["subscription_type"] == REDEMPTION_EVENT:
            self.take(message["payload"]["event"])
        elif kind == NOTIFICATION:
            self.routes[message["metadata"]["subscription_type"]].receive(message)
        return None

    def take(self, event: dict) -> None:
        if event["id"] in self.taken:
            return
        self.taken.add(event["id"])
        logger.info(f"{event['reward']['title']} redeemed by {event['user_name']} ({event['id']})")
        self.events[event["reward"]["title"]].put_nowait(event)

    def release(self, redemption: str) -> None:
        self.taken.discard(redemption)

    async def close(self, title: str, redemption: str, status: str) -> None:
        async with await helix_client(self.session) as client:
            await close_redemption(client, self.broadcaster, self.reward_ids[title], redemption, status)


async def serve(feed: RedemptionFeed, title: str, settle: Callable[[dict], Awaitable[None]]) -> None:
    while True:
        event = await feed.events[title].get()
        try:
            await settle(event)
        except Exception:  # one broken redemption must never stop its reward; it stays unfulfilled in Twitch
            logger.exception(f"{title} of {event['user_name']} failed and stays unfulfilled")
