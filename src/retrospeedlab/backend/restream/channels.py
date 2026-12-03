import httpx
from loguru import logger

from retrospeedlab.retry import transient_retry

from ..oauth.session import OAuthSession
from .grant import API_BASE

CHANNEL_META_PATH = "/v2/user/channel-meta/{id}"
REQUEST_TIMEOUT_SECONDS = 10.0


@transient_retry
async def _patch_title(client: httpx.AsyncClient, channel_id: int, title: str) -> None:
    response = await client.patch(CHANNEL_META_PATH.format(id=channel_id), json={"title": title})
    response.raise_for_status()


async def set_title(session: OAuthSession, channel_ids: tuple[int, ...], title: str) -> None:
    headers = {"Authorization": f"Bearer {await session.token()}"}
    async with httpx.AsyncClient(base_url=API_BASE, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS) as client:
        for channel_id in channel_ids:
            try:
                await _patch_title(client, channel_id, title)
            except httpx.HTTPStatusError as error:
                response = error.response
                logger.warning(f"Restream channel {channel_id} kept its title: {response.status_code} {response.text}")
    logger.info(f"Stream title: {title}")
