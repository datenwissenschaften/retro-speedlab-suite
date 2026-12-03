import json
from datetime import UTC, datetime
from urllib.parse import urlencode

import httpx
import pyarrow as pa
import pytest
import respx
from deltalake import write_deltalake
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.kofi.payment import TEST_TRANSACTION
from retrospeedlab.backend.kofi.router import kofi_router, thanks_router
from retrospeedlab.backend.lakehouse.lake import DONATIONS, SUPPORTER_COUNTS
from retrospeedlab.backend.lakehouse.outbox import DONATIONS as DONATION_TOPIC
from retrospeedlab.backend.lakehouse.outbox import LakeEvent
from retrospeedlab.backend.lakehouse.supporters import supporters
from retrospeedlab.backend.streamelements.session import STREAM_ELEMENTS_API_BASE

TOKEN = "kofi-token"
DISCORD = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
TIP = {
    "verification_token": TOKEN,
    "message_id": "m-1",
    "timestamp": "2026-11-25T10:00:00Z",
    "type": "Tip",
    "is_public": True,
    "from_name": "Jo",
    "message": "Great work!",
    "amount": "3.00",
    "currency": "EUR",
    "url": "https://ko-fi.com/Home/CoffeeShop?txid=t-1",
    "email": "jo@example.com",
    "kofi_transaction_id": "t-1",
    "is_subscription_payment": False,
    "is_first_subscription_payment": False,
    "tier_name": None,
    "shop_items": None,
}
app = FastAPI()
app.include_router(kofi_router(TOKEN, DISCORD))
app.include_router(thanks_router)
client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_database() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


@pytest.fixture
def channels() -> tuple[respx.Route, respx.Route]:
    with respx.mock:
        respx.get(f"{STREAM_ELEMENTS_API_BASE}/channels/me").mock(return_value=httpx.Response(200, json={"_id": "c"}))
        chat = respx.post(f"{STREAM_ELEMENTS_API_BASE}/bot/c/say").mock(return_value=httpx.Response(200))
        discord = respx.post(f"{DISCORD_API}/channels/records/messages").mock(return_value=httpx.Response(200))
        yield chat, discord


def send(**changes: object) -> httpx.Response:
    body = urlencode({"data": json.dumps({**TIP, **changes})})
    return client.post("/kofi/webhook", content=body, headers={"Content-Type": "application/x-www-form-urlencoded"})


def lake_payloads() -> list[dict]:
    with Session(engine) as session:
        return [event.payload for event in session.scalars(select(LakeEvent).where(LakeEvent.topic == DONATION_TOPIC))]


def shown() -> list[str]:
    return [said["text"] for said in client.get("/kofi/thanks").json()]


def test_a_tip_is_thanked_once_on_stream_in_chat_and_on_discord(channels: tuple[respx.Route, respx.Route]) -> None:
    chat, discord = channels
    assert send().status_code == 200
    assert send().status_code == 200
    assert send(message_id="m-2").status_code == 200

    assert shown() == ["Jo bought the lab a coffee: Great work!"]
    assert (
        json.loads(chat.calls[0].request.content)["message"] == "☕ Thank you! Jo bought the lab a coffee: Great work!"
    )
    assert chat.call_count == 1 and discord.call_count == 1
    [payload] = lake_payloads()
    assert payload["name"] == "Jo" and payload["amount"] == 3.0 and "email" not in payload


def test_a_wrong_token_or_a_ko_fi_test_is_stored_nowhere(channels: tuple[respx.Route, respx.Route]) -> None:
    assert send(verification_token="forged").status_code == 401
    assert send(kofi_transaction_id=TEST_TRANSACTION, from_name="Jo Example").status_code == 200
    assert shown() == [] and lake_payloads() == [] and channels[0].call_count == 0


def test_a_private_or_rude_supporter_is_thanked_without_name_or_message(
    channels: tuple[respx.Route, respx.Route],
) -> None:
    send(is_public=False)
    send(message_id="m-2", kofi_transaction_id="t-2", message="what the fuck")
    send(message_id="m-3", kofi_transaction_id="t-3", message="visit www.spam.example")

    assert shown() == [
        "Jo bought the lab a coffee",
        "Jo bought the lab a coffee",
        "Someone bought the lab a coffee",
    ]
    assert lake_payloads()[0] | {"at": None} == {
        "message_id": "m-1",
        "at": None,
        "kind": "Tip",
        "public": False,
        "name": None,
        "message": None,
        "amount": 3.0,
        "currency": "EUR",
        "subscription_payment": False,
        "first_payment": False,
    }


def test_only_the_first_monthly_payment_is_thanked(channels: tuple[respx.Route, respx.Route]) -> None:
    monthly = {"type": "Subscription", "is_subscription_payment": True, "tier_name": "Lab crew"}
    send(**monthly, is_first_subscription_payment=True)
    send(**monthly, message_id="m-2", kofi_transaction_id="t-2", is_first_subscription_payment=False)

    assert shown() == ["Jo became a monthly supporter: Great work!"]
    assert len(lake_payloads()) == 2


def test_the_site_lists_public_kofi_supporters_and_counts_every_kofi_payment() -> None:
    at = datetime(2026, 11, 25, tzinfo=UTC)
    donation = {"message": None, "at": at, "first_payment": False}
    rows = [
        {**donation, "name": "Jo", "kind": "Tip"},
        {**donation, "name": None, "kind": "Tip"},
        {**donation, "name": "Sam", "kind": "Subscription"},
        {**donation, "name": "Cheerer", "kind": "Twitch Bits"},
    ]
    counts = [{"kind": "Tip", "payments": 2}, {"kind": "Subscription", "payments": 1}]
    write_deltalake(DONATIONS.uri, pa.Table.from_pylist(rows), mode="overwrite")
    counts.append({"kind": "Twitch Bits", "payments": 5})
    write_deltalake(SUPPORTER_COUNTS.uri, pa.Table.from_pylist(counts), mode="overwrite")

    found = supporters()

    assert found.payments == 3
    assert [supporter.name for supporter in found.supporters] == ["Jo"]
