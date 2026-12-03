from datetime import datetime

from ..oauth.session import OAuthSession
from ..twitch.helix import broadcaster_id, helix_client, send
from .board import PerkBoard, Rain
from .redemption import Redemption, Rejected


async def channel_emotes(twitch: OAuthSession) -> list[str]:
    async with await helix_client(twitch) as client:
        params = {"broadcaster_id": await broadcaster_id(client)}
        emotes = (await send(client, "GET", "/chat/emotes", params, None)).json()["data"]
    return [emote["images"]["url_2x"] for emote in emotes]


async def rain_emotes(board: PerkBoard, twitch: OAuthSession, redemption: Redemption, now: datetime) -> str:
    emotes = await channel_emotes(twitch)
    if not emotes:
        raise Rejected("the channel has no emotes to rain yet.")
    perks = board.shown(now)
    rain = Rain(id=redemption.id, at=now, viewer=redemption.viewer, emotes=emotes)
    board.keep(perks.model_copy(update={"rains": [*perks.rains, rain]}))
    return "it is raining emotes on stream!"
