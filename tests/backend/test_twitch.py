import asyncio
import json
import shutil
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock, patch
from urllib.parse import parse_qs, urlparse

import httpx
import pyarrow as pa
import pytest
import respx
from deltalake import write_deltalake
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import TWITCH_CHANNEL
from retrospeedlab.backend.config import LAKE_URL, STREAM_API_KEY
from retrospeedlab.backend.database import Base, engine, utc_now
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import CONTENT_RANKING
from retrospeedlab.backend.lakehouse.outbox import LakeEvent
from retrospeedlab.backend.oauth.router import oauth_router
from retrospeedlab.backend.oauth.session import OAuthSession
from retrospeedlab.backend.oauth.store import seed_refresh_token, store_refresh_token, stored_refresh_token
from retrospeedlab.backend.twitch.channel_keeper import ChannelKeeper
from retrospeedlab.backend.twitch.chat_guard import BLOCKED_TERMS, ChatGuard
from retrospeedlab.backend.twitch.clip_router import clip_router
from retrospeedlab.backend.twitch.clips import ClipMaker
from retrospeedlab.backend.twitch.grant import PROVIDER, REDIRECT_URI, TOKEN_URL, twitch_client
from retrospeedlab.backend.twitch.helix import HELIX_BASE
from retrospeedlab.backend.twitch.predictions import VALIDATE_URL
from retrospeedlab.backend.twitch.profile import (
    BIO_LIMIT,
    CHANNEL_ARMS,
    MAX_TAGS,
    TAG_SETS,
    TITLE_LIMIT,
    TITLES,
    channel_bio,
    channel_tags,
    channel_title,
)
from retrospeedlab.backend.twitch.raid import RAID_SCOPE
from retrospeedlab.backend.twitch.schedule import SCHEDULE_SCOPE
from retrospeedlab.backend.twitch.settings import TwitchSettings

from .moments import IDLE, moment
from .switches import SWITCHED_OFF

TWITCH = TwitchSettings(client_id="client", client_secret="secret")
GRANT = {"access_token": "access", "refresh_token": "rotated", "expires_in": 14400, "scope": [], "token_type": "bearer"}
RETRO = {"data": [{"id": "27284", "name": "Retro"}]}
NONE = {"data": []}
UNTRUE_CLAIMS = ("world record", "record", "#1", "fastest ever", "best ever", "free", "giveaway", "guaranteed")
LONG_GAME = "The Very Long Name of an Eight-Bit Game"
SWITCHED_ON = SWITCHED_OFF.model_copy(
    update={"switches": SWITCHED_OFF.switches.model_copy(update={"twitch_channel": True, "stream_signals": True})}
)


@pytest.fixture
def channel_ranking() -> Iterator[None]:
    share = 1 / len(CHANNEL_ARMS)
    rows = [
        {"surface": "twitch_channel", "item": arm, "sampled_rank": rank, "share": share, "computed_at": utc_now()}
        for rank, arm in enumerate(CHANNEL_ARMS, start=1)
    ]
    write_deltalake(CONTENT_RANKING.uri, pa.Table.from_pylist(rows), mode="overwrite")
    lake.served_rows.clear()
    yield
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()


def test_tags_follow_twitch_rules() -> None:
    assert channel_tags("RetroSpeedLab24", ("GameDev",)) == [
        "AI",
        "Speedrun",
        "TAS",
        "RetroSpeedLab24",
        "RetroGaming",
        "English",
        "GameDev",
    ]
    with pytest.raises(ValueError):
        channel_tags("Game Boy", ())
    with pytest.raises(ValueError):
        channel_tags("RetroSpeedLab24", ("AI",))


def test_every_tag_set_fits_beside_the_common_tags() -> None:
    for tags in TAG_SETS.values():
        assert len(channel_tags("RetroSpeedLab24", tags)) <= MAX_TAGS
    assert len(set(TAG_SETS.values())) == len(TAG_SETS)


def test_bio_names_the_game_and_fits() -> None:
    assert channel_bio("Pixel Pilgrim", "Any%").endswith("Now: Pixel Pilgrim, Any%.")
    long = channel_bio("A" * 50 + " " + "B" * 80, "Any%")
    assert len(long) <= BIO_LIMIT
    assert long.endswith("…")


def test_title_names_the_game_and_fails_when_too_long() -> None:
    assert (
        channel_title(TITLES["hunt"], "Saltskid", "RetroSpeedLab24")
        == "AI hunts the fastest Saltskid run, live | RetroSpeedLab24 by RetroSpeedLab"
    )
    with pytest.raises(ValueError, match="at most 140"):
        channel_title(TITLES["hunt"], "A" * 120, "RetroSpeedLab24")


def test_every_title_is_short_english_and_claims_nothing_untrue() -> None:
    for template in TITLES.values():
        title = channel_title(template, LONG_GAME, "RetroSpeedLab24")
        assert len(title) <= TITLE_LIMIT
        assert LONG_GAME in title and title.isascii()
        assert not any(claim in title.lower() for claim in UNTRUE_CLAIMS), title


def test_the_arms_pair_every_tag_set_with_every_title_and_retro_hunt_comes_first() -> None:
    assert len(CHANNEL_ARMS) == len(TAG_SETS) * len(TITLES)
    assert next(iter(CHANNEL_ARMS)) == "retro_hunt"
    assert {(arm.tags, arm.title) for arm in CHANNEL_ARMS.values()} == {
        (tags, title) for tags in TAG_SETS.values() for title in TITLES.values()
    }


def test_authorize_url_asks_for_the_scopes() -> None:
    query = parse_qs(urlparse(twitch_client(TWITCH).authorize_url("state")).query)
    scopes = set(query["scope"][0].split())
    assert {"channel:manage:broadcast", "channel:read:redemptions", "clips:edit"} <= scopes
    assert {"moderator:manage:chat_settings", "moderator:manage:blocked_terms", "channel:manage:moderators"} <= scopes
    assert {RAID_SCOPE, SCHEDULE_SCOPE} <= scopes
    assert query["redirect_uri"] == [REDIRECT_URI]


@respx.mock
def test_only_the_stream_channel_can_connect_twitch() -> None:
    store_refresh_token(PROVIDER, "channel")
    app = FastAPI()
    app.include_router(oauth_router(OAuthSession(twitch_client(TWITCH))))
    browser = TestClient(app)
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
    validate = respx.get(VALIDATE_URL)

    def connected_as(login: str) -> httpx.Response:
        validate.mock(return_value=httpx.Response(200, json={"login": login, "scopes": []}))
        started = browser.post(f"/{PROVIDER}/connect", headers={"X-API-Key": STREAM_API_KEY})
        state = parse_qs(urlparse(started.json()["authorize_url"]).query)["state"][0]
        return browser.get(f"/{PROVIDER}/callback", params={"code": "code", "state": state})

    stranger = connected_as("someone_else")
    assert stranger.status_code == 403 and TWITCH_CHANNEL in stranger.json()["detail"]
    assert stored_refresh_token(PROVIDER) == "channel"
    assert connected_as(TWITCH_CHANNEL).json() == {"connected": True}
    assert stored_refresh_token(PROVIDER) == "rotated"


def _mock_helix(games: list[dict], search: dict) -> tuple[respx.Route, respx.Route, respx.Route]:
    token = respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
    respx.get(f"{HELIX_BASE}/users").mock(return_value=httpx.Response(200, json={"data": [{"id": "42"}]}))
    respx.get(f"{HELIX_BASE}/games").mock(side_effect=[httpx.Response(200, json=game) for game in games])
    respx.get(f"{HELIX_BASE}/search/categories").mock(return_value=httpx.Response(200, json=search))
    channel = respx.patch(f"{HELIX_BASE}/channels").mock(return_value=httpx.Response(204))
    bio = respx.put(f"{HELIX_BASE}/users").mock(return_value=httpx.Response(200, json={"data": []}))
    respx.get(VALIDATE_URL).mock(return_value=httpx.Response(200, json={"scopes": []}))
    return channel, bio, token


def live(login: str, viewers: int) -> dict:
    return {"user_id": f"id-{login}", "user_login": login, "viewer_count": viewers}


@respx.mock
def test_a_new_block_raids_the_smallest_watched_channel_in_the_category() -> None:
    seed_refresh_token(PROVIDER, "first")
    channel, _, _ = _mock_helix([RETRO, RETRO], NONE)
    respx.get(VALIDATE_URL).mock(return_value=httpx.Response(200, json={"scopes": [RAID_SCOPE]}))
    others = [live("big", 40), live("idle", 0), live("small", 3), {**live("us", 1), "user_id": "42"}]
    streams = respx.get(f"{HELIX_BASE}/streams").mock(return_value=httpx.Response(200, json={"data": others}))
    raids = respx.post(f"{HELIX_BASE}/raids").mock(return_value=httpx.Response(200, json={"data": []}))
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF)
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(keeper.observe(None, run, None))
    assert raids.call_count == 0
    keeper.tried_at -= 600
    asyncio.run(keeper.observe(run, replace(run, slug="drumfort", game="Drumfort"), None))
    assert channel.call_count == 2
    assert streams.calls.last.request.url.params["game_id"] == "27284"
    assert dict(raids.calls.last.request.url.params) == {"from_broadcaster_id": "42", "to_broadcaster_id": "id-small"}


@respx.mock
def test_without_the_raid_scope_a_new_block_raids_no_one() -> None:
    seed_refresh_token(PROVIDER, "first")
    channel, _, _ = _mock_helix([RETRO, RETRO], NONE)
    raids = respx.post(f"{HELIX_BASE}/raids").mock(return_value=httpx.Response(200, json={"data": []}))
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF)
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(keeper.observe(None, run, None))
    keeper.tried_at -= 600
    asyncio.run(keeper.observe(run, replace(run, slug="drumfort", game="Drumfort"), None))
    assert channel.call_count == 2
    assert raids.call_count == 0


@respx.mock
def test_a_channel_that_refuses_the_raid_keeps_the_new_block() -> None:
    seed_refresh_token(PROVIDER, "first")
    _mock_helix([RETRO, RETRO], NONE)
    respx.get(VALIDATE_URL).mock(return_value=httpx.Response(200, json={"scopes": [RAID_SCOPE]}))
    respx.get(f"{HELIX_BASE}/streams").mock(return_value=httpx.Response(200, json={"data": [live("closed", 2)]}))
    respx.post(f"{HELIX_BASE}/raids").mock(return_value=httpx.Response(400, json={"message": "no raids"}))
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF)
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(keeper.observe(None, run, None))
    keeper.tried_at -= 600
    drumfort = replace(run, slug="drumfort", game="Drumfort")
    asyncio.run(keeper.observe(run, drumfort, None))
    assert keeper.applied == (drumfort.game, drumfort.collection, drumfort.category)


@respx.mock
def test_keeper_sets_category_tags_and_bio_once() -> None:
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, "first")
    channel, bio, token = _mock_helix([RETRO], NONE)
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF)
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(keeper.observe(None, run, None))
    asyncio.run(keeper.observe(run, run, None))
    assert channel.call_count == 1
    request = channel.calls.last.request
    assert request.url.params["broadcaster_id"] == "42"
    assert request.headers["Client-Id"] == "client"
    assert b'"game_id":"27284"' in request.content
    assert b'"title":"AI hunts the fastest Pixel Pilgrim run, live' in request.content
    assert "Now: Pixel Pilgrim, Any%." in bio.calls.last.request.url.params["description"]
    assert b"client_secret=secret" in token.calls.last.request.content
    assert stored_refresh_token(PROVIDER) == "rotated"


@respx.mock
def test_keeper_streams_every_game_in_the_retro_category() -> None:
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, "first")
    channel, _, _ = _mock_helix([NONE], RETRO)
    asyncio.run(
        ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF).observe(
            None, moment(7, 74.76, None, IDLE), None
        )
    )
    games = [call.request for call in respx.calls if call.request.url.path.endswith("/games")]
    assert games[0].url.params["name"] == "Retro"
    assert b'"game_id":"27284"' in channel.calls.last.request.content


@respx.mock
def test_keeper_fails_without_a_retro_category() -> None:
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, "first")
    channel, _, _ = _mock_helix([NONE], NONE)
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF)
    with pytest.raises(LookupError):
        asyncio.run(keeper.observe(None, moment(7, 74.76, None, IDLE), None))
    assert channel.call_count == 0


def shown_arm(request: httpx.Request, game: str) -> str:
    body = json.loads(request.content)
    assert body["game_id"] == RETRO["data"][0]["id"]
    return next(
        name
        for name, arm in CHANNEL_ARMS.items()
        if body["tags"] == channel_tags("RetroSpeedLab24", arm.tags)
        and body["title"] == channel_title(arm.title, game, "RetroSpeedLab24")
    )


@respx.mock
def test_switched_on_the_keeper_holds_one_arm_per_turn_and_keeps_its_exposure(channel_ranking: None) -> None:
    seed_refresh_token(PROVIDER, "first")
    channel, _, _ = _mock_helix([RETRO, RETRO], NONE)
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_ON)
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(keeper.observe(None, run, None))
    keeper.tried_at -= 600
    asyncio.run(keeper.observe(run, run, None))
    assert channel.call_count == 1
    shown = shown_arm(channel.calls.last.request, "Pixel Pilgrim")
    tags = json.loads(channel.calls.last.request.content)["tags"]
    assert tags == channel_tags("RetroSpeedLab24", CHANNEL_ARMS[shown].tags)
    assert keeper.shown is not None and keeper.shown.pick.mode in ("adaptive", "holdout")
    games = [call.request for call in respx.calls if call.request.url.path.endswith("/games")]
    assert [request.url.params["name"] for request in games] == ["Retro"]

    keeper.tried_at -= 600
    asyncio.run(keeper.observe(run, replace(run, slug="drumfort", game="Drumfort"), None))
    assert channel.call_count == 2
    assert shown_arm(channel.calls.last.request, "Drumfort") == shown
    with Session(engine) as session:
        kept = session.scalars(select(LakeEvent).where(LakeEvent.topic == "stream.exposures")).all()
    assert [event.payload["item"] for event in kept] == [shown]
    assert kept[0].payload["surface"] == "twitch_channel"
    assert kept[0].payload["game"] == run.slug
    assert kept[0].payload["ended_at"] > kept[0].payload["started_at"]


@respx.mock
def test_switched_off_the_keeper_keeps_retro_and_the_current_title_and_keeps_no_exposure() -> None:
    seed_refresh_token(PROVIDER, "first")
    channel, _, _ = _mock_helix([RETRO, RETRO], NONE)
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF)
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(keeper.observe(None, run, None))
    keeper.tried_at -= 600
    asyncio.run(keeper.observe(run, replace(run, slug="drumfort", game="Drumfort"), None))
    assert shown_arm(channel.calls[0].request, "Pixel Pilgrim") == "retro_hunt"
    assert (
        b'"title":"AI hunts the fastest Drumfort run, live | RetroSpeedLab24 by RetroSpeedLab"'
        in channel.calls.last.request.content
    )
    with Session(engine) as session:
        assert not session.scalars(select(LakeEvent).where(LakeEvent.topic == "stream.exposures")).all()


@respx.mock
def test_the_chat_guard_opens_chat_guards_it_and_adds_only_missing_terms_and_moderators() -> None:
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, "first")
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
    bots = [{"id": "7", "login": "streamelements"}, {"id": "8", "login": "sery_bot"}]
    respx.get(f"{HELIX_BASE}/users").mock(
        side_effect=[httpx.Response(200, json={"data": [{"id": "42"}]}), httpx.Response(200, json={"data": bots})]
    )
    chat = respx.patch(f"{HELIX_BASE}/chat/settings").mock(return_value=httpx.Response(200, json={"data": []}))
    automod = respx.put(f"{HELIX_BASE}/moderation/automod/settings").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    listed_terms = {"data": [{"text": "Free Nitro"}]}
    respx.get(f"{HELIX_BASE}/moderation/blocked_terms").mock(return_value=httpx.Response(200, json=listed_terms))
    added_terms = respx.post(f"{HELIX_BASE}/moderation/blocked_terms").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    listed_moderators = {"data": [{"user_login": "streamelements"}]}
    respx.get(f"{HELIX_BASE}/moderation/moderators").mock(return_value=httpx.Response(200, json=listed_moderators))
    added_moderators = respx.post(f"{HELIX_BASE}/moderation/moderators").mock(return_value=httpx.Response(204))

    guard = ChatGuard(OAuthSession(twitch_client(TWITCH)))
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(guard.observe(None, run, None))
    asyncio.run(guard.observe(run, run, None))

    assert chat.call_count == 1 and b'"follower_mode":false' in chat.calls.last.request.content
    assert b'"swearing":0' in automod.calls.last.request.content
    assert added_terms.call_count == len(BLOCKED_TERMS) - 1
    assert added_moderators.call_count == 1 and added_moderators.calls.last.request.url.params["user_id"] == "8"


@respx.mock
def test_shown_consumes_an_offline_clip_and_can_announce_the_next_one() -> None:
    seed_refresh_token(PROVIDER, "first")
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
    respx.get(f"{HELIX_BASE}/users").mock(return_value=httpx.Response(200, json={"data": [{"id": "42"}]}))
    clips = respx.post(f"{HELIX_BASE}/clips", params={"broadcaster_id": "42"}).mock(
        side_effect=[httpx.Response(404), httpx.Response(202, json={"data": [{"id": "Highlight"}]})]
    )
    maker = ClipMaker(OAuthSession(twitch_client(TWITCH)), None)
    maker.pending.update({"First": "First record", "Second": "Second record"})
    app = FastAPI()
    app.include_router(clip_router(maker))

    with TestClient(app) as client, patch("retrospeedlab.backend.twitch.clips.say", new_callable=AsyncMock) as say:
        headers = {"X-API-Key": STREAM_API_KEY}
        response = client.post("/live/clips", params={"part": "First"}, headers=headers)
        assert response.status_code == 204
        assert "First" not in maker.pending
        say.assert_not_awaited()
        assert client.post("/live/clips", params={"part": "Second"}, headers=headers).status_code == 204
        assert clips.call_count == 1

        maker.clipped_at = -float("inf")
        assert client.post("/live/clips", params={"part": "Second"}, headers=headers).status_code == 204
        assert clips.call_count == 2
        say.assert_awaited_once_with("🎬 Clipped: Second record https://clips.twitch.tv/Highlight")


@respx.mock
@pytest.mark.parametrize(("path", "status_code"), [("users", 404), ("clips", 403)])
def test_clip_errors_other_than_create_404_still_surface(path: str, status_code: int) -> None:
    seed_refresh_token(PROVIDER, "first")
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
    if path == "clips":
        respx.get(f"{HELIX_BASE}/users").mock(return_value=httpx.Response(200, json={"data": [{"id": "42"}]}))
    respx.route(method="POST" if path == "clips" else "GET", url=f"{HELIX_BASE}/{path}").mock(
        return_value=httpx.Response(status_code)
    )
    maker = ClipMaker(OAuthSession(twitch_client(TWITCH)), None)
    maker.pending["First"] = "First record"

    with pytest.raises(httpx.HTTPStatusError) as error:
        asyncio.run(maker.shown("First"))
    assert error.value.response.status_code == status_code


@respx.mock
def test_the_first_block_puts_a_daily_retro_schedule_on_twitch_once() -> None:
    seed_refresh_token(PROVIDER, "first")
    _mock_helix([RETRO, RETRO], NONE)
    respx.get(VALIDATE_URL).mock(return_value=httpx.Response(200, json={"scopes": [SCHEDULE_SCOPE]}))
    respx.get(f"{HELIX_BASE}/schedule").mock(return_value=httpx.Response(404, json={"message": "no segments"}))
    segments = respx.post(f"{HELIX_BASE}/schedule/segment").mock(return_value=httpx.Response(200, json={}))
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF)
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(keeper.observe(None, run, None))
    keeper.tried_at -= 600
    asyncio.run(keeper.observe(run, replace(run, slug="drumfort", game="Drumfort"), None))
    bodies = [json.loads(call.request.content) for call in segments.calls]
    assert len(bodies) == 7
    assert len({body["start_time"] for body in bodies}) == 7
    assert all(body["start_time"].endswith("T00:00:00Z") for body in bodies)
    assert {(body["category_id"], body["is_recurring"], body["duration"]) for body in bodies} == {
        ("27284", True, "1380")
    }
    assert segments.calls.last.request.url.params["broadcaster_id"] == "42"


@respx.mock
def test_an_existing_twitch_schedule_stays_as_it_is() -> None:
    seed_refresh_token(PROVIDER, "first")
    _mock_helix([RETRO], NONE)
    respx.get(VALIDATE_URL).mock(return_value=httpx.Response(200, json={"scopes": [SCHEDULE_SCOPE]}))
    respx.get(f"{HELIX_BASE}/schedule").mock(return_value=httpx.Response(200, json={"data": {"segments": []}}))
    segments = respx.post(f"{HELIX_BASE}/schedule/segment").mock(return_value=httpx.Response(200, json={}))
    asyncio.run(
        ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF).observe(
            None, moment(7, 74.76, None, IDLE), None
        )
    )
    assert segments.call_count == 0


@respx.mock
def test_without_the_schedule_scope_the_channel_still_changes_and_asks_again_next_block() -> None:
    seed_refresh_token(PROVIDER, "first")
    channel, _, _ = _mock_helix([RETRO, RETRO], NONE)
    schedule = respx.get(f"{HELIX_BASE}/schedule").mock(return_value=httpx.Response(404, json={}))
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF)
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(keeper.observe(None, run, None))
    assert schedule.call_count == 0 and not keeper.scheduled
    keeper.tried_at -= 600
    asyncio.run(keeper.observe(run, replace(run, slug="drumfort", game="Drumfort"), None))
    assert channel.call_count == 2


@respx.mock
def test_a_refused_schedule_keeps_the_block_and_is_not_asked_again() -> None:
    seed_refresh_token(PROVIDER, "first")
    _mock_helix([RETRO], NONE)
    respx.get(VALIDATE_URL).mock(return_value=httpx.Response(200, json={"scopes": [SCHEDULE_SCOPE]}))
    respx.get(f"{HELIX_BASE}/schedule").mock(return_value=httpx.Response(404, json={}))
    segments = respx.post(f"{HELIX_BASE}/schedule/segment").mock(return_value=httpx.Response(400, json={}))
    keeper = ChannelKeeper(OAuthSession(twitch_client(TWITCH)), SWITCHED_OFF)
    run = moment(7, 74.76, None, IDLE)
    asyncio.run(keeper.observe(None, run, None))
    assert segments.call_count == 1
    assert keeper.scheduled and keeper.applied == (run.game, run.collection, run.category)
