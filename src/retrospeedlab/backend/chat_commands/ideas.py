import httpx
from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from loguru import logger

from ..discord.post import Announcement, announce
from ..discord.settings import DiscordSettings

PER_VIEWER = parse("1/10 minutes")
IN_ALL = parse("20/hour")
ALL_VIEWERS = "all"
limiter = MovingWindowRateLimiter(MemoryStorage())


async def send_idea(discord: DiscordSettings | None, viewer: str, text: str, channel_url: str) -> str:
    idea = text.strip()
    if discord is None:
        return f"@{viewer} the idea box is closed right now."
    if not idea:
        return f"@{viewer} type the idea after the command, like: !idea a race against the AI"
    if not limiter.test(PER_VIEWER, viewer.lower()):
        return f"@{viewer} one idea every 10 minutes, please."
    if not limiter.hit(IN_ALL, ALL_VIEWERS):
        return f"@{viewer} the idea box is full for this hour, try again later."
    limiter.hit(PER_VIEWER, viewer.lower())
    try:
        announcement = Announcement(discord.ideas_channel, None, f"💡 Idea from {viewer}", idea, channel_url)
        await announce(discord.token, announcement)
    except httpx.HTTPError as error:
        logger.error(f"The idea of {viewer} did not reach Discord: {error!r}")
        return f"@{viewer} Discord did not take the idea, try again in a while."
    logger.info(f"Discord: idea from {viewer}")
    return f"@{viewer} thanks, your idea is with the owner on Discord."
