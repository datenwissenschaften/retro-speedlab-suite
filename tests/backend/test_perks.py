import asyncio
import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from functools import partial

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.games.runs import GameRun
from retrospeedlab.backend.live import router as live_router
from retrospeedlab.backend.main import app
from retrospeedlab.backend.oauth.session import OAuthSession
from retrospeedlab.backend.oauth.store import seed_refresh_token
from retrospeedlab.backend.perks.board import Perks
from retrospeedlab.backend.perks.desk import PerkDesk
from retrospeedlab.backend.perks.game_pick import pick_game
from retrospeedlab.backend.perks.pick_prompt import PROMPT_LIMIT, PickPrompt, pick_prompt
from retrospeedlab.backend.perks.redemption import Redemption, Rejected, read_redemption
from retrospeedlab.backend.perks.rewards import NAME_WORKER, PICK_GAME
from retrospeedlab.backend.perks.worker_names import MAX_NAMED, clean_name, name_worker
from retrospeedlab.backend.streamelements.session import STREAM_ELEMENTS_API_BASE
from retrospeedlab.backend.twitch.grant import PROVIDER, TOKEN_URL, twitch_client
from retrospeedlab.backend.twitch.helix import HELIX_BASE
from retrospeedlab.backend.twitch.redemptions import RedemptionFeed
from retrospeedlab.backend.twitch.rewards import CANCELED, FULFILLED, REDEMPTION_EVENT, Reward, reward_id
from retrospeedlab.backend.twitch.settings import TwitchSettings
from retrospeedlab.backend.twitch.support import SupportFeed

from .test_games import COLLECTION, UPLOAD, published, snapshot, turn_of
from .test_questions import GRANT

STREAM = {"X-API-Key": "stream-key"}
NOW = datetime.now(UTC)

client = TestClient(app)


@pytest.fixture(autouse=True)
def games() -> Iterator[None]:
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(delete(GameRun))
        session.commit()
    published(COLLECTION)
    live_router.perks.keep(Perks(workers=[], pick=None, rains=[]))
    turn_of(["comet_courier", "blinkwisp", "zenith_rush"])
    with respx.mock(assert_all_called=False):
        yield


def redeemed(reward: str, answer: str) -> Redemption:
    return Redemption(id=f"{reward}-{answer}", reward=reward, viewer="viewer", input=answer)


@pytest.mark.parametrize("name", ["Titan", "Hello", "Speedy42", "Classic", "Kappa", "Shell"])
def test_a_plain_worker_name_is_kept(name: str) -> None:
    assert clean_name(name) == name


@pytest.mark.parametrize(
    "name", ["no", "two words", "averyveryverylongname", "fuck", "xFuckx", "f4ck", "BigShit", "Hell"]
)
def test_a_rude_or_odd_worker_name_is_refused(name: str) -> None:
    with pytest.raises(Rejected):
        clean_name(name)


def test_worker_names_are_unique_and_limited() -> None:
    board = live_router.perks
    names = ["Ada", "Bob", "Cyd", "Dot"][:MAX_NAMED]
    for name in names:
        asyncio.run(name_worker(board, redeemed(NAME_WORKER.title, name), NOW))

    with pytest.raises(Rejected, match="already"):
        asyncio.run(name_worker(board, redeemed(NAME_WORKER.title, "ada"), NOW))
    with pytest.raises(Rejected, match="taken"):
        asyncio.run(name_worker(board, redeemed(NAME_WORKER.title, "Eve"), NOW))
    assert [worker["name"] for worker in client.get("/live/perks", headers=STREAM).json()["workers"]] == names
    assert board.shown(NOW + timedelta(hours=1)).workers == []


def test_a_picked_game_is_on_stream_for_ten_minutes_while_the_search_stays() -> None:
    now = datetime.now(UTC)
    client.put("/live/snapshot", content=snapshot("comet_courier", 70.0, now), headers=UPLOAD)
    client.put("/games/blinkwisp/snapshot", content=snapshot("blinkwisp", 50.0, now), headers=UPLOAD)
    board = live_router.perks

    with pytest.raises(Rejected, match="Blinkwisp, Zenith Rush"):
        asyncio.run(pick_game(board, redeemed(PICK_GAME.title, "Comet Courier"), now))
    with pytest.raises(Rejected, match="no proven run"):
        asyncio.run(pick_game(board, redeemed(PICK_GAME.title, "zenith rush"), now))
    asyncio.run(pick_game(board, redeemed(PICK_GAME.title, "Blink Wisp"), now))
    with pytest.raises(Rejected, match="Blinkwisp is on stream for 10 more min"):
        asyncio.run(pick_game(board, redeemed(PICK_GAME.title, "Zenith Rush"), now))

    shown = client.get("/live/snapshot", headers=STREAM).json()["metadata"]
    assert (shown["speedrun"]["game"]["id"], shown["pick"]["viewer"]) == ("blinkwisp", "viewer")
    assert live_router.live_game() == "comet_courier"
    board.keep(board.shown(now + timedelta(minutes=10)))
    shown = client.get("/live/snapshot", headers=STREAM).json()["metadata"]
    assert shown["speedrun"]["game"]["id"] == "comet_courier"


def test_a_missing_reward_is_created_with_its_cooldown() -> None:
    with respx.mock(base_url=HELIX_BASE) as mock:
        mock.get("/channel_points/custom_rewards").mock(return_value=httpx.Response(200, json={"data": []}))
        created = mock.post("/channel_points/custom_rewards").mock(
            return_value=httpx.Response(200, json={"data": [{"id": "name"}]})
        )
        assert asyncio.run(_reward_id(NAME_WORKER)) == "name"

    body = json.loads(created.calls[0].request.content)
    assert (body["title"], body["is_global_cooldown_enabled"], body["global_cooldown_seconds"]) == (
        NAME_WORKER.title,
        True,
        900,
    )


def _listed(cooldown: bool, seconds: int) -> dict:
    setting = {"is_enabled": cooldown, "global_cooldown_seconds": seconds}
    return {"data": [{"id": "pick", "title": PICK_GAME.title, "global_cooldown_setting": setting}]}


def test_the_pick_reward_loses_its_global_cooldown_once() -> None:
    with respx.mock(base_url=HELIX_BASE) as mock:
        mock.get("/channel_points/custom_rewards").mock(
            side_effect=[httpx.Response(200, json=_listed(True, 600)), httpx.Response(200, json=_listed(False, 600))]
        )
        updated = mock.patch("/channel_points/custom_rewards").mock(return_value=httpx.Response(200, json={}))
        assert asyncio.run(_reward_id(PICK_GAME)) == "pick"
        assert asyncio.run(_reward_id(PICK_GAME)) == "pick"

    assert updated.call_count == 1
    assert updated.calls[0].request.url.params["id"] == "pick"
    assert json.loads(updated.calls[0].request.content) == {"is_global_cooldown_enabled": False}


async def _reward_id(reward: Reward) -> str:
    async with httpx.AsyncClient(base_url=HELIX_BASE) as helix:
        return await reward_id(helix, "42", reward)


def _event(redemption: str, viewer: str, answer: str) -> dict:
    event = {"id": redemption, "user_name": viewer, "user_input": answer, "reward": {"title": NAME_WORKER.title}}
    metadata = {"message_type": "notification", "message_id": redemption, "subscription_type": REDEMPTION_EVENT}
    return {"metadata": metadata, "payload": {"event": event}}


def test_the_desk_fulfills_a_good_redemption_and_cancels_a_rejected_one() -> None:
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, "first")
    session = OAuthSession(twitch_client(TwitchSettings(client_id="id", client_secret="secret")))
    feed = RedemptionFeed(session, (NAME_WORKER,), (SupportFeed(session),))
    feed.broadcaster, feed.reward_ids = "42", {NAME_WORKER.title: "name"}
    desk = PerkDesk(feed, {NAME_WORKER: partial(name_worker, live_router.perks)})
    with respx.mock(assert_all_called=False) as mock:
        mock.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
        mock.get(f"{STREAM_ELEMENTS_API_BASE}/channels/me").mock(return_value=httpx.Response(200, json={"_id": "se"}))
        said = mock.post(f"{STREAM_ELEMENTS_API_BASE}/bot/se/say").mock(return_value=httpx.Response(200))
        closed = mock.patch(f"{HELIX_BASE}/channel_points/custom_rewards/redemptions").mock(
            return_value=httpx.Response(200, json={"data": []})
        )
        for message in (_event("bad", "rude", " fuck "), _event("good", "kind", "Ada")):
            feed.receive(message)
            asyncio.run(desk.settle(read_redemption(feed.events[NAME_WORKER.title].get_nowait())))

    statuses = {call.request.url.params["id"]: json.loads(call.request.content)["status"] for call in closed.calls}
    assert statuses == {"bad": CANCELED, "good": FULFILLED}
    assert "Your points are back." in json.loads(said.calls[0].request.content)["message"]
    assert [worker.name for worker in live_router.perks.shown(datetime.now(UTC)).workers] == ["Ada"]


def test_a_redemption_the_database_cannot_take_is_left_for_the_next_sweep() -> None:
    session = OAuthSession(twitch_client(TwitchSettings(client_id="id", client_secret="secret")))
    feed = RedemptionFeed(session, (NAME_WORKER,), (SupportFeed(session),))

    async def database_down(redemption: Redemption, now: datetime) -> str:
        raise OperationalError("SELECT 1", {}, ConnectionError("the database system is in recovery mode"))

    desk = PerkDesk(feed, {NAME_WORKER: database_down})
    feed.receive(_event("later", "kind", "Ada"))
    with respx.mock(assert_all_called=False) as mock:
        closed = mock.patch(f"{HELIX_BASE}/channel_points/custom_rewards/redemptions")
        asyncio.run(desk.settle(read_redemption(feed.events[NAME_WORKER.title].get_nowait())))

    assert not closed.called
    assert "later" not in feed.taken


def test_the_pick_prompt_names_the_searched_games_and_fits_twitch() -> None:
    assert pick_prompt([]) == PICK_GAME.prompt
    assert pick_prompt(["Blinkwisp", "Zenith Rush"]).endswith("Searched now: Blinkwisp, Zenith Rush")
    assert len(pick_prompt([f"Game number {number}" for number in range(24)])) <= PROMPT_LIMIT


def test_the_pick_prompt_follows_the_searched_games_once_per_change() -> None:
    seed_refresh_token(PROVIDER, "first")
    prompt = PickPrompt(OAuthSession(twitch_client(TwitchSettings(client_id="id", client_secret="secret"))))
    with respx.mock(assert_all_called=False) as mock:
        mock.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
        mock.get(f"{HELIX_BASE}/users").mock(return_value=httpx.Response(200, json={"data": [{"id": "42"}]}))
        mock.get(f"{HELIX_BASE}/channel_points/custom_rewards").mock(
            return_value=httpx.Response(200, json=_listed(False, 0))
        )
        updated = mock.patch(f"{HELIX_BASE}/channel_points/custom_rewards").mock(
            return_value=httpx.Response(200, json={})
        )
        asyncio.run(prompt.update(datetime.now(UTC)))
        asyncio.run(prompt.update(datetime.now(UTC)))
        turn_of(["blinkwisp"])
        asyncio.run(prompt.update(datetime.now(UTC)))

    prompts = [json.loads(call.request.content)["prompt"] for call in updated.calls]
    assert len(prompts) == 2
    assert "Searched now: " in prompts[0] and prompts[1].endswith("Searched now: Blinkwisp")
