import asyncio
import json
from collections.abc import Iterator
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
import respx
from loguru import logger
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.presence import presence_client
from retrospeedlab.backend.oauth.session import OAuthSession
from retrospeedlab.backend.oauth.store import seed_refresh_token
from retrospeedlab.backend.twitch.chat_bridge import CHAT_MESSAGE, ChatBridge
from retrospeedlab.backend.twitch.grant import PROVIDER, SCOPES, TOKEN_URL, twitch_client
from retrospeedlab.backend.twitch.helix import HELIX_BASE
from retrospeedlab.backend.twitch.predictions import VALIDATE_URL
from retrospeedlab.backend.twitch.redemptions import RedemptionFeed
from retrospeedlab.backend.twitch.settings import TwitchSettings
from retrospeedlab.backend.twitch.support import SupportFeed

from .test_questions import GRANT

scenarios("features/twitch_chat_bridge.feature")

CHANNEL = "777"
OWNER = "1001"
BROADCASTER = "42"
CHAT_SCOPES = ["user:read:chat", "user:write:chat"]
SENT = {"data": [{"message_id": "t1", "is_sent": True, "drop_reason": None}]}
DROPPED = {"data": [{"message_id": "", "is_sent": False, "drop_reason": {"code": "msg_duplicate", "message": "x"}}]}
AUTHORS = {
    "the owner": (int(OWNER), False, int(CHANNEL)),
    "another member": (2002, False, int(CHANNEL)),
    "the bot": (3003, True, int(CHANNEL)),
    "the owner in another place": (int(OWNER), False, 888),
}


@pytest.fixture
def mock() -> Iterator[respx.MockRouter]:
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, "first")
    with respx.mock(assert_all_called=False) as router:
        router.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
        router.post(f"{HELIX_BASE}/eventsub/subscriptions").mock(return_value=httpx.Response(202, json={}))
        router.post(f"{HELIX_BASE}/chat/messages").mock(return_value=httpx.Response(200, json=SENT))
        router.post(f"{DISCORD_API}/channels/{CHANNEL}/messages").mock(
            return_value=httpx.Response(200, json={"id": "d1"})
        )
        yield router


@pytest.fixture
def bridge() -> ChatBridge:
    session = OAuthSession(twitch_client(TwitchSettings(client_id="client", client_secret="secret")))
    return ChatBridge(session, "bot-token", CHANNEL, OWNER)


@pytest.fixture
def logged() -> Iterator[list[str]]:
    lines: list[str] = []
    sink = logger.add(lambda message: lines.append(message.record["message"]), level="INFO")
    yield lines
    logger.remove(sink)


def _start(bridge: ChatBridge, mock: respx.MockRouter, scopes: list[str]) -> None:
    async def subscribe() -> None:
        async with httpx.AsyncClient(base_url=HELIX_BASE) as helix:
            await bridge.subscribe(helix, "socket", BROADCASTER)

    mock.get(VALIDATE_URL).mock(return_value=httpx.Response(200, json={"scopes": scopes}))
    asyncio.run(subscribe())


def _discord_message(author: str, text: str) -> Mock:
    message = Mock()
    message.author.id, message.author.bot, message.channel.id = AUTHORS[author]
    message.content = text
    message.add_reaction = AsyncMock()
    return message


def _chat_notification(message_id: str, name: str, text: str) -> dict:
    metadata = {"message_id": "n1", "message_type": "notification", "subscription_type": CHAT_MESSAGE}
    event = {"message_id": message_id, "chatter_user_name": name, "message": {"text": text}}
    return {"metadata": metadata, "payload": {"event": event}}


def _deliver(bridge: ChatBridge, notification: dict) -> None:
    support = SupportFeed(bridge.session)
    RedemptionFeed(bridge.session, (), (support, bridge)).receive(notification)
    assert support.events.empty()
    asyncio.run(bridge.forward(bridge.events.get_nowait()))


def _said(mock: respx.MockRouter) -> list[dict]:
    return [json.loads(call.request.content) for call in mock.calls if call.request.url.path == "/helix/chat/messages"]


def _posted(mock: respx.MockRouter) -> list[dict]:
    return [json.loads(call.request.content) for call in mock.calls if call.request.url.host == "discord.com"]


def _subscribed(mock: respx.MockRouter) -> list[dict]:
    path = "/helix/eventsub/subscriptions"
    return [json.loads(call.request.content) for call in mock.calls if call.request.url.path == path]


@given("the chat bridge follows the Twitch chat")
def follows(bridge: ChatBridge, mock: respx.MockRouter) -> None:
    _start(bridge, mock, CHAT_SCOPES)
    [subscription] = _subscribed(mock)
    assert subscription["type"] == CHAT_MESSAGE
    assert subscription["condition"] == {"broadcaster_user_id": BROADCASTER, "user_id": BROADCASTER}
    assert subscription["transport"] == {"method": "websocket", "session_id": "socket"}


@when("the bridge starts on a Twitch session signed in without the chat scopes")
def starts_without_scopes(bridge: ChatBridge, mock: respx.MockRouter, logged: list[str]) -> None:
    _start(bridge, mock, ["bits:read"])


@when("the bridge starts on a Twitch session that already follows the chat")
def starts_already_following(bridge: ChatBridge, mock: respx.MockRouter) -> None:
    conflict = httpx.Response(409, json={"error": "Conflict", "status": 409, "message": "subscription already exists"})
    mock.post(f"{HELIX_BASE}/eventsub/subscriptions").mock(return_value=conflict)
    _start(bridge, mock, CHAT_SCOPES)


@then("the owner's Discord message is sent to the Twitch chat")
def sent_to_twitch(bridge: ChatBridge, mock: respx.MockRouter) -> None:
    message = writes(bridge, "the owner", "hello")
    message.add_reaction.assert_awaited_once_with("✅")
    assert [said["message"] for said in _said(mock)] == ["hello"]


@when(parsers.parse('a viewer named "{name}" writes "{text}" in the Twitch chat'))
def viewer_writes(bridge: ChatBridge, name: str, text: str) -> None:
    _deliver(bridge, _chat_notification("v1", name, text))


@given(parsers.parse('the owner wrote "{text}" in the bridge channel'), target_fixture="message")
@when(parsers.parse('the owner writes "{text}" in the bridge channel'), target_fixture="message")
def owner_writes(bridge: ChatBridge, text: str) -> Mock:
    return writes(bridge, "the owner", text)


@when(parsers.parse("the owner writes a message of {length:d} characters in the bridge channel"))
def owner_writes_long(bridge: ChatBridge, length: int) -> None:
    writes(bridge, "the owner", "a" * length)


@when(parsers.parse('the owner writes "{text}" in the bridge channel and Twitch drops it'), target_fixture="message")
def owner_writes_dropped(bridge: ChatBridge, mock: respx.MockRouter, text: str) -> Mock:
    mock.post(f"{HELIX_BASE}/chat/messages").mock(return_value=httpx.Response(200, json=DROPPED))
    return writes(bridge, "the owner", text)


@when(parsers.parse('{author} posts "{text}" in the bridge channel'))
def writes(bridge: ChatBridge, author: str, text: str) -> Mock:
    message = _discord_message(author, text)
    asyncio.run(bridge.on_message(message))
    return message


@when("Twitch reports that message in its chat")
def echo(bridge: ChatBridge) -> None:
    _deliver(bridge, _chat_notification("t1", "RetroSpeedLab", "Thanks for watching!"))


@then(parsers.parse('the Discord channel shows "{line}"'))
def discord_shows(mock: respx.MockRouter, line: str) -> None:
    assert [post["content"] for post in _posted(mock)] == [line]


@then("the post pings nobody")
def pings_nobody(mock: respx.MockRouter) -> None:
    assert [post["allowed_mentions"] for post in _posted(mock)] == [{"parse": []}]


@then(parsers.parse('the Twitch chat receives "{text}" from the broadcaster'))
def twitch_receives(mock: respx.MockRouter, text: str) -> None:
    assert _said(mock) == [{"broadcaster_id": BROADCASTER, "sender_id": BROADCASTER, "message": text}]


@then(parsers.parse("the Twitch chat receives the first {length:d} characters"))
def twitch_receives_cut(mock: respx.MockRouter, length: int) -> None:
    assert [said["message"] for said in _said(mock)] == ["a" * length]


@then(parsers.parse('the owner\'s message gets "{reaction}"'))
def reacted(message: Mock, reaction: str) -> None:
    message.add_reaction.assert_awaited_once_with(reaction)


@then("nothing is sent to the Twitch chat")
def nothing_sent(mock: respx.MockRouter) -> None:
    assert _said(mock) == []


@then("nothing is posted to the Discord channel")
def nothing_posted(mock: respx.MockRouter) -> None:
    assert _posted(mock) == []


@then("it follows nothing")
def follows_nothing(mock: respx.MockRouter) -> None:
    assert _subscribed(mock) == []


@then(parsers.parse('the backend warns "{line}"'))
def warns(logged: list[str], line: str) -> None:
    assert line in logged


@then(parsers.parse('the owner\'s Discord message gets "{reaction}"'))
def unsent(bridge: ChatBridge, mock: respx.MockRouter, reaction: str) -> None:
    message = writes(bridge, "the owner", "hello")
    message.add_reaction.assert_awaited_once_with(reaction)
    assert _said(mock) == []


def test_the_owner_grant_asks_for_the_chat_scopes() -> None:
    assert set(CHAT_SCOPES) <= set(SCOPES.split())


def test_only_the_bridge_asks_discord_for_message_content(bridge: ChatBridge) -> None:
    assert not presence_client(None, "1001", "900").intents.message_content
    client = presence_client(bridge, "1001", "900")
    assert client.intents.message_content and client.intents.guild_messages
    assert vars(client)["on_message"] == bridge.on_message
