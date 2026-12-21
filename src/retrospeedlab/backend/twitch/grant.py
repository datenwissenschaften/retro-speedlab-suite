from functools import partial
from urllib.parse import quote, urlencode

import httpx

from retrospeedlab.addresses import API_URL, TWITCH_CHANNEL
from retrospeedlab.retry import transient_retry

from ..oauth.client import OAuthClient
from .settings import TwitchSettings

PROVIDER = "twitch"
AUTHORIZE_URL = "https://id.twitch.tv/oauth2/authorize"
TOKEN_URL = "https://id.twitch.tv/oauth2/token"
VALIDATE_URL = "https://id.twitch.tv/oauth2/validate"
CODE_GRANT = "authorization_code"
REDIRECT_URI = f"{API_URL}/twitch/callback"
SCOPES = (
    "channel:manage:broadcast user:edit channel:manage:redemptions channel:read:redemptions clips:edit "
    "moderator:manage:chat_settings moderator:manage:automod_settings moderator:manage:blocked_terms "
    "channel:manage:moderators channel:manage:predictions bits:read channel:read:subscriptions channel:manage:raids "
    "channel:manage:schedule user:read:chat user:write:chat"
)
REQUEST_TIMEOUT_SECONDS = 10.0


def _authorize_url(twitch: TwitchSettings, state: str) -> str:
    query = {
        "response_type": "code",
        "client_id": twitch.client_id,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
    }
    return f"{AUTHORIZE_URL}?{urlencode(query, quote_via=quote)}"


@transient_retry
async def _request_token(twitch: TwitchSettings, form: dict[str, str]) -> dict:
    credentials = {"client_id": twitch.client_id, "client_secret": twitch.client_secret}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.post(TOKEN_URL, data={**form, **credentials})
        response.raise_for_status()
        grant = response.json()
        if form["grant_type"] == CODE_GRANT:
            await _refuse_other_accounts(client, grant["access_token"])
    return grant


async def _refuse_other_accounts(client: httpx.AsyncClient, access_token: str) -> None:
    response = await client.get(VALIDATE_URL, headers={"Authorization": f"OAuth {access_token}"})
    response.raise_for_status()
    login = response.json()["login"]
    if login != TWITCH_CHANNEL:
        raise PermissionError(f"Twitch signed in as {login}; sign in as {TWITCH_CHANNEL}, the stream's channel")


def twitch_client(twitch: TwitchSettings) -> OAuthClient:
    return OAuthClient(
        provider=PROVIDER,
        client_id=twitch.client_id,
        redirect_uri=REDIRECT_URI,
        authorize_url=partial(_authorize_url, twitch),
        request_token=partial(_request_token, twitch),
    )
