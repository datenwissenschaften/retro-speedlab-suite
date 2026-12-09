import httpx
from cachetools import TTLCache, cached
from loguru import logger

from retrospeedlab.addresses import TWITCH_CHANNEL

from ..twitch.settings import TwitchSettings

TOKEN_URL = "https://id.twitch.tv/oauth2/token"
STREAMS_URL = "https://api.twitch.tv/helix/streams"
TOKEN_SECONDS = 3600
TIMEOUT_SECONDS = 10.0


@cached(TTLCache(maxsize=1, ttl=TOKEN_SECONDS))
def app_token(settings: TwitchSettings) -> str:
    credentials = {
        "client_id": settings.client_id,
        "client_secret": settings.client_secret,
        "grant_type": "client_credentials",
    }
    return httpx.post(TOKEN_URL, data=credentials, timeout=TIMEOUT_SECONDS).raise_for_status().json()["access_token"]


def channel_live(settings: TwitchSettings) -> bool:
    try:
        headers = {"Authorization": f"Bearer {app_token(settings)}", "Client-Id": settings.client_id}
        response = httpx.get(
            STREAMS_URL, params={"user_login": TWITCH_CHANNEL}, headers=headers, timeout=TIMEOUT_SECONDS
        )
        return bool(response.raise_for_status().json()["data"])
    except httpx.HTTPError as error:
        logger.warning(f"Alerts: Twitch's live status cannot be read: {error!r}")
        return False
