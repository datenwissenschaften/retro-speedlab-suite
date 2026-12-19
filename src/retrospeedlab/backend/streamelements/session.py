import httpx
from tenacity import retry, retry_if_exception, stop_after_attempt

from retrospeedlab.retry import transient

from ..config import STREAM_ELEMENTS_JWT

STREAM_ELEMENTS_API_BASE = "https://api.streamelements.com/kappa/v2"
HEADERS = {"Authorization": f"Bearer {STREAM_ELEMENTS_JWT}"}
SESSION_READ_ATTEMPTS = 2


async def channel_id(client: httpx.AsyncClient) -> str:
    channel = await client.get(f"{STREAM_ELEMENTS_API_BASE}/channels/me", headers=HEADERS)
    channel.raise_for_status()
    return channel.json()["_id"]


@retry(
    retry=retry_if_exception(transient),
    stop=stop_after_attempt(SESSION_READ_ATTEMPTS),
    reraise=True,
)
async def session_data(client: httpx.AsyncClient) -> dict:
    session = await client.get(f"{STREAM_ELEMENTS_API_BASE}/sessions/{await channel_id(client)}", headers=HEADERS)
    session.raise_for_status()
    return session.json()["data"]
