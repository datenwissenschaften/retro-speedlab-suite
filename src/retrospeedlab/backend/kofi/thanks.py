import re
from datetime import datetime
from textwrap import shorten

from better_profanity import profanity
from loguru import logger
from pydantic import BaseModel

from ..discord.post import Announcement, announce
from ..discord.settings import DiscordSettings
from ..streamelements.chat import tell
from .payment import TWITCH_BITS, TWITCH_GIFT, TWITCH_SUB, Donation

KOFI_URL = "https://ko-fi.com/retrospeedlab"
TITLE = "☕ Thank you!"
SOMEONE = "Someone"
COFFEE = frozenset({"Donation", "Tip"})
MONTHLY = "Subscription"
NAME_LIMIT = 24
MESSAGE_LIMIT = 60
ELLIPSIS = "…"
LINK = re.compile(r"://|www\.", re.IGNORECASE)


def shown(text: str | None, limit: int) -> str | None:
    if text is None:
        return None
    line = " ".join(text.split())
    if not line or LINK.search(line) or profanity.contains_profanity(line):
        return None
    return shorten(line, limit, placeholder=ELLIPSIS)


class Thanks(BaseModel):
    id: str
    at: datetime
    text: str


def deed(donation: Donation) -> str | None:
    if donation.kind in COFFEE:
        return "bought the lab a coffee"
    if donation.kind == MONTHLY and donation.first_payment:
        return "became a monthly supporter"
    if donation.kind == TWITCH_BITS:
        return f"cheered {donation.amount:.0f} Bits"
    if donation.kind == TWITCH_SUB:
        return "subscribed on Twitch" if donation.first_payment else "resubscribed on Twitch"
    if donation.kind == TWITCH_GIFT:
        return "gifted a sub" if donation.amount == 1 else f"gifted {donation.amount:.0f} subs"
    return None


def thanks(donation: Donation) -> Thanks | None:
    done = deed(donation)
    if done is None:
        return None
    name = shown(donation.name, NAME_LIMIT)
    message = shown(donation.message, MESSAGE_LIMIT)
    text = f"{SOMEONE if name is None else name} {done}" + ("" if message is None else f": {message}")
    return Thanks(id=donation.message_id, at=donation.at, text=text)


async def celebrate(said: Thanks, discord: DiscordSettings | None) -> None:
    await tell(f"{TITLE} {said.text}")
    if discord is not None:
        await announce(discord.token, Announcement(discord.records_channel, None, TITLE, said.text, KOFI_URL))
    logger.info(f"Ko-fi: {said.text}")
