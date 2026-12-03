import httpx
from agentic_data_analyst import Reply
from loguru import logger

from retrospeedlab.addresses import API_URL

FEED_URL = f"{API_URL}/live/oracle"
TIMEOUT_SECONDS = 10.0
# Guard replies and refusals never reach the stream.
SPOKEN = ("answered", "cached")


class StreamFeed:
    """Tells the backend what the Oracle answered, so the stream overlay shows it; never who asked."""

    def __init__(self, client: httpx.AsyncClient, key: str):
        self.client = client
        self.key = key

    async def tell(self, question: str, reply: Reply) -> None:
        if reply.outcome not in SPOKEN:
            return
        try:
            response = await self.client.post(
                FEED_URL,
                json={"question": question, "answer": reply.text},
                headers={"X-API-Key": self.key},
                timeout=TIMEOUT_SECONDS,
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            logger.warning(f"Ask me anything: the stream did not hear the Oracle's answer: {error!r}")
