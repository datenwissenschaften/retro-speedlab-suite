import asyncio

import httpx
import respx

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.engagement.settings import ENGAGEMENT
from retrospeedlab.backend.narration.events import FASTER, START
from retrospeedlab.backend.narration.openrouter import COMPLETIONS_URL
from retrospeedlab.backend.oauth.session import OAuthSession
from retrospeedlab.backend.oauth.store import seed_refresh_token, stored_refresh_token
from retrospeedlab.backend.restream.channels import set_title
from retrospeedlab.backend.restream.grant import API_BASE, PROVIDER, TOKEN_URL, restream_client
from retrospeedlab.backend.restream.settings import RestreamSettings
from retrospeedlab.backend.restream.title_keeper import TitleKeeper
from retrospeedlab.backend.restream.titles import FACTS, TITLE_LIMIT, template_title

from .moments import IDLE, STUCK, WORKING, moment

RESTREAM = RestreamSettings(client_id="id", client_secret="secret", refresh_token="first", channel_ids=(11, 12))
GRANT = {"access_token": "access", "refresh_token": "second", "expires_in": 3600}


def test_templates_rotate_and_fit() -> None:
    run = moment(7, 74.76, None, IDLE)
    titles = {template_title(run, None, rotation, FACTS) for rotation in range(2)}
    assert len(titles) == 2
    assert all(len(title) <= TITLE_LIMIT and "1:14.76" in title for title in titles)
    assert "new best: 1:14.76" in template_title(run, FASTER, 0, FACTS)
    assert "Tower 2" in template_title(moment(7, 74.76, STUCK, IDLE), None, 0, FACTS)
    assert "Claude" in template_title(moment(7, 74.76, STUCK, WORKING), None, 0, FACTS)


@respx.mock
def test_title_reaches_every_channel_with_a_rotated_token() -> None:
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, RESTREAM.refresh_token)
    token = respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
    first = respx.patch(f"{API_BASE}/v2/user/channel-meta/11").mock(return_value=httpx.Response(200))
    second = respx.patch(f"{API_BASE}/v2/user/channel-meta/12").mock(return_value=httpx.Response(400))
    session = OAuthSession(restream_client(RESTREAM))
    asyncio.run(set_title(session, RESTREAM.channel_ids, "AI speedruns"))
    asyncio.run(set_title(session, RESTREAM.channel_ids, "AI speedruns again"))
    assert token.call_count == 1
    assert b"refresh_token=first" in token.calls.last.request.content
    assert token.calls.last.request.headers["Authorization"].startswith("Basic ")
    assert stored_refresh_token(PROVIDER) == "second"
    seed_refresh_token(PROVIDER, "stale")
    assert stored_refresh_token(PROVIDER) == "second"
    assert first.calls.last.request.content == b'{"title":"AI speedruns again"}'
    assert first.calls.last.request.headers["Authorization"] == "Bearer access"
    assert second.call_count == 2


@respx.mock
def test_a_bad_gateway_on_the_token_is_retried(monkeypatch) -> None:
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, RESTREAM.refresh_token)
    token = respx.post(TOKEN_URL).mock(side_effect=[httpx.Response(502), httpx.Response(200, json=GRANT)])

    async def sleep(seconds: float) -> None:
        pass

    monkeypatch.setattr(asyncio, "sleep", sleep)
    session = OAuthSession(restream_client(RESTREAM))

    assert asyncio.run(session.token()) == "access"
    assert token.call_count == 2


@respx.mock
def test_keeper_falls_back_to_a_template_when_the_model_invents() -> None:
    answer = {
        "choices": [{"message": {"content": "AI finishes in 0:59.9"}}],
    }
    respx.post(COMPLETIONS_URL).mock(return_value=httpx.Response(200, json=answer))
    keeper = TitleKeeper(
        OAuthSession(restream_client(RESTREAM)),
        RESTREAM.channel_ids,
        {"api_key": "key", "model": "anthropic/claude-haiku-5.5"},
        ENGAGEMENT,
    )
    run = moment(7, 74.76, None, IDLE)
    assert asyncio.run(keeper.compose(None, run, START)) == template_title(run, None, 0, FACTS)
