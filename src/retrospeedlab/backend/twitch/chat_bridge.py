import asyncio

import discord
import httpx
from discord.utils import escape_markdown
from loguru import logger

from ..discord.post import post
from ..oauth.session import OAuthSession
from .failures import FAILURES
from .helix import helix_client, send
from .predictions import granted_scopes
from .rewards import SUBSCRIPTIONS_PATH
from .support import SCOPE_CHECK_SECONDS

CHAT_MESSAGE = "channel.chat.message"
CHAT_SCOPES = ("user:read:chat", "user:write:chat")
CHAT_PATH = "/chat/messages"
MESSAGE_LIMIT = 500
SENT = "✅"
NOT_SENT = "❌"


def discord_line(event: dict) -> dict[str, object]:
    line = f"**{escape_markdown(event['chatter_user_name'])}**: {escape_markdown(event['message']['text'])}"
    return {"content": line, "allowed_mentions": {"parse": []}}


class ChatBridge:
    def __init__(self, session: OAuthSession, token: str, channel: str, owner: str) -> None:
        self.session = session
        self.token = token
        self.channel = channel
        self.owner = owner
        self.kinds = (CHAT_MESSAGE,)
        self.events: asyncio.Queue[dict] = asyncio.Queue()
        self.sent: set[str] = set()
        self.socket = ""
        self.broadcaster = ""
        self.followed = False

    async def subscribe(self, client: httpx.AsyncClient, session_id: str, broadcaster: str) -> None:
        self.socket, self.broadcaster, self.followed = session_id, broadcaster, False
        await self._follow_granted(client)

    async def _follow_granted(self, client: httpx.AsyncClient) -> None:
        missing = sorted(set(CHAT_SCOPES) - set(await granted_scopes(self.session)))
        if missing:
            scopes = " ".join(missing)
            logger.warning(f"The Twitch chat bridge waits for the owner to sign Twitch in again with {scopes}")
            return
        condition = {"broadcaster_user_id": self.broadcaster, "user_id": self.broadcaster}
        transport = {"method": "websocket", "session_id": self.socket}
        body = {"type": CHAT_MESSAGE, "version": "1", "condition": condition, "transport": transport}
        try:
            await send(client, "POST", SUBSCRIPTIONS_PATH, {}, body)
        except httpx.HTTPStatusError as error:
            # Twitch answers 409 when this session already follows the chat, as after a retried POST it had taken
            if error.response.status_code != httpx.codes.CONFLICT:
                raise
        self.followed = True
        logger.info("The Twitch chat bridge follows the Twitch chat")

    async def watch_scopes(self) -> None:
        while True:
            await asyncio.sleep(SCOPE_CHECK_SECONDS)
            if not self.socket or self.followed:
                continue
            try:
                async with await helix_client(self.session) as client:
                    await self._follow_granted(client)
            except FAILURES as error:
                logger.error(f"The Twitch chat bridge could not follow the Twitch chat yet: {error!r}")

    def receive(self, message: dict) -> None:
        self.events.put_nowait(message["payload"]["event"])

    async def run(self) -> None:
        while True:
            await self.forward(await self.events.get())

    async def forward(self, event: dict) -> None:
        # shortcut: an echo that arrives before Twitch answers the send is posted, fine while that stays rare
        if event["message_id"] in self.sent:
            self.sent.discard(event["message_id"])
            return
        try:
            await post(self.token, self.channel, discord_line(event))
        except httpx.HTTPError as error:
            logger.error(f"The Twitch chat bridge lost a chat message on its way to Discord: {error!r}")

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or str(message.author.id) != self.owner or str(message.channel.id) != self.channel:
            return
        await message.add_reaction(SENT if await self.say(message.content) else NOT_SENT)

    async def say(self, text: str) -> bool:
        if not self.followed:
            logger.warning("The Twitch chat bridge sends nothing until it follows the Twitch chat")
            return False
        body = {"broadcaster_id": self.broadcaster, "sender_id": self.broadcaster, "message": text[:MESSAGE_LIMIT]}
        try:
            async with await helix_client(self.session) as client:
                sent = (await send(client, "POST", CHAT_PATH, {}, body)).json()["data"][0]
        except httpx.HTTPError as error:
            logger.error(f"Twitch refused the owner's chat message: {error!r}")
            return False
        if not sent["is_sent"]:
            logger.warning(f"Twitch dropped the owner's chat message: {sent['drop_reason']}")
            return False
        self.sent.add(sent["message_id"])
        return True
