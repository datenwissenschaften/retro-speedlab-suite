import httpx
from loguru import logger

from retrospeedlab.retry import transient_retry

from .session import HEADERS, STREAM_ELEMENTS_API_BASE, channel_id

REQUEST_TIMEOUT_SECONDS = 10.0


@transient_retry
async def say(message: str) -> None:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        channel = await channel_id(client)
        response = await client.post(
            f"{STREAM_ELEMENTS_API_BASE}/bot/{channel}/say", headers=HEADERS, json={"message": message}
        )
        response.raise_for_status()


async def tell(line: str) -> None:
    try:
        await say(line)
    except httpx.HTTPError as error:
        logger.warning(f"Chat did not get {line!r}: {error!r}")
