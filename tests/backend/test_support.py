import asyncio
import json

import httpx
import pytest
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.kofi.router import thanks_router
from retrospeedlab.backend.lakehouse.outbox import DONATIONS, LakeEvent
from retrospeedlab.backend.oauth.session import OAuthSession
from retrospeedlab.backend.oauth.store import seed_refresh_token
from retrospeedlab.backend.streamelements.session import STREAM_ELEMENTS_API_BASE
from retrospeedlab.backend.twitch.grant import PROVIDER, SCOPES, TOKEN_URL, twitch_client
from retrospeedlab.backend.twitch.helix import HELIX_BASE
from retrospeedlab.backend.twitch.predictions import VALIDATE_URL
from retrospeedlab.backend.twitch.redemptions import RedemptionFeed
from retrospeedlab.backend.twitch.settings import TwitchSettings
from retrospeedlab.backend.twitch.support import CHEER, GIFT, RESUBSCRIBE, SUBSCRIBE, SupportFeed

from .test_questions import GRANT

app = FastAPI()
app.include_router(thanks_router)
client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_database() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, "first")


def _feed() -> SupportFeed:
    return SupportFeed(OAuthSession(twitch_client(TwitchSettings(client_id="client", client_secret="secret"))))


def _notification(message_id: str, kind: str, event: dict) -> dict:
    metadata = {
        "message_id": message_id,
        "message_type": "notification",
        "message_timestamp": "2026-11-25T20:00:00.123456789Z",
        "subscription_type": kind,
    }
    return {"metadata": metadata, "payload": {"event": event}}


def _said() -> respx.Route:
    respx.get(f"{STREAM_ELEMENTS_API_BASE}/channels/me").mock(return_value=httpx.Response(200, json={"_id": "se"}))
    return respx.post(f"{STREAM_ELEMENTS_API_BASE}/bot/se/say").mock(return_value=httpx.Response(200))


def _subscribed(scopes: list[str]) -> list[str]:
    async def subscribe() -> None:
        async with httpx.AsyncClient(base_url=HELIX_BASE) as helix:
            await feed.subscribe(helix, "socket", "42")

    feed = _feed()
    with respx.mock as mock:
        mock.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
        mock.get(VALIDATE_URL).mock(return_value=httpx.Response(200, json={"scopes": scopes}))
        posted = mock.post(f"{HELIX_BASE}/eventsub/subscriptions").mock(return_value=httpx.Response(202, json={}))
        asyncio.run(subscribe())
    return [json.loads(call.request.content)["type"] for call in posted.calls]


def test_bits_and_subs_wait_for_their_scopes_without_failing() -> None:
    assert _subscribed(["channel:read:redemptions"]) == []
    assert _subscribed(["bits:read"]) == [CHEER]
    assert _subscribed(SCOPES.split()) == [CHEER, SUBSCRIBE, RESUBSCRIBE, GIFT]


def test_the_owner_grant_asks_for_bits_and_subscriptions() -> None:
    assert {"bits:read", "channel:read:subscriptions"} <= set(SCOPES.split())


def test_cheers_and_subs_reach_the_support_feed_not_the_rewards() -> None:
    support = _feed()
    feed = RedemptionFeed(support.session, (), (support,))
    feed.receive(_notification("m1", CHEER, {}))
    assert support.events.qsize() == 1


@respx.mock
def test_each_cheer_and_sub_is_stored_once_thanked_on_stream_and_sent_to_the_lake() -> None:
    said = _said()
    feed = _feed()
    cheer = {"is_anonymous": False, "user_name": "Jo", "message": "Cheer100 great run", "bits": 100}
    resub = {"user_name": "Sam", "tier": "1000", "message": {"text": "Back again"}, "cumulative_months": 3}
    messages = [
        _notification("m1", CHEER, cheer),
        _notification("m1", CHEER, cheer),
        _notification("m2", SUBSCRIBE, {"user_name": "Gifted", "tier": "1000", "is_gift": True}),
        _notification("m3", SUBSCRIBE, {"user_name": "Ada", "tier": "2000", "is_gift": False}),
        _notification("m4", RESUBSCRIBE, resub),
        _notification("m5", GIFT, {"user_name": None, "tier": "1000", "total": 1, "is_anonymous": True}),
        _notification("m6", GIFT, {"user_name": "Max", "tier": "1000", "total": 5, "is_anonymous": False}),
    ]
    for message in messages:
        assert asyncio.run(feed.thank(message))

    lines = [json.loads(call.request.content)["message"] for call in said.calls]
    assert lines == [
        "💜 Thank you! Jo cheered 100 Bits: great run",
        "💜 Thank you! Ada subscribed on Twitch",
        "💜 Thank you! Sam resubscribed on Twitch: Back again",
        "💜 Thank you! Someone gifted a sub",
        "💜 Thank you! Max gifted 5 subs",
    ]
    assert [said["text"] for said in client.get("/kofi/thanks").json()][0] == "Max gifted 5 subs"
    with Session(engine) as session:
        events = session.scalars(select(LakeEvent).where(LakeEvent.topic == DONATIONS)).all()
    sent = [(event.payload["kind"], event.payload["amount"], event.payload["currency"]) for event in events]
    assert sent == [
        ("Twitch Bits", 100.0, "BITS"),
        ("Twitch Sub", 1.0, "SUBS"),
        ("Twitch Sub", 1.0, "SUBS"),
        ("Twitch Gift", 1.0, "SUBS"),
        ("Twitch Gift", 5.0, "SUBS"),
    ]
