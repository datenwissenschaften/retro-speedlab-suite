import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.autonomy import switch
from retrospeedlab.backend.autonomy.switch import AutonomySwitch, paused, set_up_switch
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.main import app
from retrospeedlab.backend.promotion.router import interactions_router
from tests.backend.test_promotion import APPROVER, SETTINGS, clicked

CARD = "card-1"


@pytest.fixture(autouse=True)
def no_switch() -> None:
    with Session(engine) as session:
        session.execute(delete(AutonomySwitch))
        session.commit()


@pytest.fixture
def posted(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, object]]:
    cards: list[dict[str, object]] = []

    async def post_message(_: str, __: str, body: dict[str, object], ___: None) -> str:
        cards.append(body)
        return CARD

    monkeypatch.setattr(switch, "post_message", post_message)
    return cards


def press(user: str, action: str) -> dict:
    app = FastAPI()
    app.include_router(interactions_router(SETTINGS, None))
    interaction = {"type": 3, "member": {"user": {"id": user}}, "data": {"custom_id": f"autonomy:{action}"}}
    return clicked(TestClient(app), interaction, "1")


def labels(card: dict) -> list[str]:
    return [button["label"] for row in card["components"] for button in row["components"]]


def test_the_switch_card_is_posted_once_and_starts_running(posted: list[dict[str, object]]) -> None:
    asyncio.run(set_up_switch("bot-token", "promotion"))
    asyncio.run(set_up_switch("bot-token", "promotion"))

    assert len(posted) == 1
    assert labels(posted[0]) == ["Pause"]
    with Session(engine) as session:
        assert not paused(session)
        assert session.get_one(AutonomySwitch, 1).message == CARD


def test_the_owner_pauses_and_resumes_everything_that_goes_out(posted: list[dict[str, object]]) -> None:
    asyncio.run(set_up_switch("bot-token", "promotion"))

    paused_card = press(APPROVER, "pause")
    with Session(engine) as session:
        assert paused(session)
    resumed_card = press(APPROVER, "resume")

    assert paused_card["type"] == 7
    assert labels(paused_card["data"]) == ["Resume"]
    assert labels(resumed_card["data"]) == ["Pause"]
    with Session(engine) as session:
        assert not paused(session)


def test_only_the_owner_can_pause(posted: list[dict[str, object]]) -> None:
    asyncio.run(set_up_switch("bot-token", "promotion"))

    answer = press("13", "pause")

    assert answer["data"]["flags"] == 64
    with Session(engine) as session:
        assert not paused(session)


def test_an_unset_switch_fails_loudly() -> None:
    with Session(engine) as session, pytest.raises(LookupError, match="switch"):
        paused(session)


def test_the_maintainer_reads_the_switch_with_its_key(posted: list[dict[str, object]]) -> None:
    asyncio.run(set_up_switch("bot-token", "promotion"))
    client = TestClient(app)

    assert client.get("/autonomy/switch", headers={"X-API-Key": "upload-key"}).json() == {"paused": False}
    assert client.get("/autonomy/switch", headers={"X-API-Key": "wrong"}).status_code == 401
