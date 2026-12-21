from datetime import UTC, datetime, time, timedelta

import httpx
from loguru import logger

from ..oauth.session import OAuthSession
from .helix import send
from .predictions import granted_scopes

SCHEDULE_SCOPE = "channel:manage:schedule"
SCHEDULE_TITLE = "An AI speedruns 8-bit games live, around the clock"
TIMEZONE = "UTC"
# Twitch's longest segment; one weekly segment per day keeps the 24/7 stream on the schedule every day
SEGMENT_MINUTES = 1380
DAYS = 7
NOT_FOUND = 404
REFUSED = (400, 403)


def daily_segments(today: datetime) -> list[datetime]:
    midnight = datetime.combine(today.date(), time(), UTC)
    return [midnight + timedelta(days=day) for day in range(1, DAYS + 1)]


async def has_schedule(client: httpx.AsyncClient, broadcaster: str) -> bool:
    try:
        await send(client, "GET", "/schedule", {"broadcaster_id": broadcaster}, None)
    except httpx.HTTPStatusError as error:
        if error.response.status_code != NOT_FOUND:
            raise
        return False
    return True


async def keep_schedule(
    session: OAuthSession, client: httpx.AsyncClient, broadcaster: str, game_id: str, today: datetime
) -> bool:
    if SCHEDULE_SCOPE not in await granted_scopes(session):
        logger.warning(f"The Twitch schedule waits for the owner to sign Twitch in again with {SCHEDULE_SCOPE}")
        return False
    if await has_schedule(client, broadcaster):
        return True
    params = {"broadcaster_id": broadcaster}
    for start in daily_segments(today):
        body = {
            "start_time": start.isoformat().replace("+00:00", "Z"),
            "timezone": TIMEZONE,
            "duration": str(SEGMENT_MINUTES),
            "is_recurring": True,
            "category_id": game_id,
            "title": SCHEDULE_TITLE,
        }
        try:
            await send(client, "POST", "/schedule/segment", params, body)
        except httpx.HTTPStatusError as error:
            # a refused segment would be refused again every block; the next backend start tries once more
            if error.response.status_code not in REFUSED:
                raise
            logger.warning(f"Twitch refused the schedule: {error.response.text}")
            return True
    logger.info(f"Twitch shows {SCHEDULE_TITLE!r} every day of its schedule")
    return True
