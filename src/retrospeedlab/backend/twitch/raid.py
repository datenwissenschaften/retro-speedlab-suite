import httpx
from loguru import logger

from ..oauth.session import OAuthSession
from .helix import send
from .predictions import granted_scopes

RAID_SCOPE = "channel:manage:raids"
STREAMS_PAGE = 100
LANGUAGE = "en"
REFUSED = (400, 409)


async def raid_target(client: httpx.AsyncClient, broadcaster: str, game_id: str) -> dict | None:
    params = {"game_id": game_id, "type": "live", "language": LANGUAGE, "first": STREAMS_PAGE}
    streams = (await send(client, "GET", "/streams", params, None)).json()["data"]
    # the smallest watched channel notices a raid most and is the likeliest to raid back
    watched = [stream for stream in streams if stream["user_id"] != broadcaster and stream["viewer_count"] > 0]
    return min(watched, key=lambda stream: stream["viewer_count"]) if watched else None


async def raid_next_door(session: OAuthSession, client: httpx.AsyncClient, broadcaster: str, game_id: str) -> None:
    if RAID_SCOPE not in await granted_scopes(session):
        logger.warning(f"Twitch raids wait for the owner to sign Twitch in again with {RAID_SCOPE}")
        return
    target = await raid_target(client, broadcaster, game_id)
    if target is None:
        logger.info("Twitch raids no one: no other watched channel is live in the category")
        return
    params = {"from_broadcaster_id": broadcaster, "to_broadcaster_id": target["user_id"]}
    try:
        await send(client, "POST", "/raids", params, None)
    except httpx.HTTPStatusError as error:
        # a channel may refuse raids or a raid may still be pending; the next block tries another
        if error.response.status_code not in REFUSED:
            raise
        logger.warning(f"Twitch could not raid {target['user_login']}: {error.response.text}")
        return
    logger.info(f"Twitch raids {target['user_login']} ({target['viewer_count']} viewers)")
