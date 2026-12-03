from functools import partial
from urllib.parse import urlencode

import httpx

from retrospeedlab.addresses import API_URL
from retrospeedlab.retry import transient_retry

from ..oauth.client import OAuthClient
from .settings import RestreamSettings

PROVIDER = "restream"
API_BASE = "https://api.restream.io"
LOGIN_URL = f"{API_BASE}/login"
TOKEN_URL = f"{API_BASE}/oauth/token"
REDIRECT_URI = f"{API_URL}/restream/callback"
REQUEST_TIMEOUT_SECONDS = 10.0


def _authorize_url(restream: RestreamSettings, state: str) -> str:
    query = {"response_type": "code", "client_id": restream.client_id, "redirect_uri": REDIRECT_URI, "state": state}
    return f"{LOGIN_URL}?{urlencode(query)}"


@transient_retry
async def _request_token(restream: RestreamSettings, form: dict[str, str]) -> dict:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.post(TOKEN_URL, data=form, auth=(restream.client_id, restream.client_secret))
        response.raise_for_status()
    return response.json()


def restream_client(restream: RestreamSettings) -> OAuthClient:
    return OAuthClient(
        provider=PROVIDER,
        client_id=restream.client_id,
        redirect_uri=REDIRECT_URI,
        authorize_url=partial(_authorize_url, restream),
        request_token=partial(_request_token, restream),
    )
