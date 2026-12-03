from dataclasses import dataclass
from urllib.parse import quote, urlencode

import httpx

from .model import NAME_LENGTH
from .settings import DiscordLogin

AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
TOKEN_URL = "https://discord.com/api/oauth2/token"
USER_URL = "https://discord.com/api/users/@me"
SCOPE = "identify"
REQUEST_TIMEOUT_SECONDS = 10.0


@dataclass(slots=True, frozen=True)
class DiscordPlayer:
    discord_id: str
    name: str
    avatar: str | None


def authorize_url(login: DiscordLogin, state: str, redirect_uri: str, prompt: str) -> str:
    query = {
        "response_type": "code",
        "client_id": login.client_id,
        "redirect_uri": redirect_uri,
        "scope": SCOPE,
        "state": state,
        "prompt": prompt,
    }
    return f"{AUTHORIZE_URL}?{urlencode(query, quote_via=quote)}"


def display_name(user: dict[str, str | None]) -> str:
    name = user["global_name"] or user["username"]
    if name is None:
        raise ValueError(f"The Discord user {user['id']} has no name")
    return name[:NAME_LENGTH]


async def signed_in_player(login: DiscordLogin, code: str, redirect_uri: str) -> DiscordPlayer:
    form = {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        grant = await client.post(TOKEN_URL, data=form, auth=(login.client_id, login.client_secret))
        grant.raise_for_status()
        user = await client.get(USER_URL, headers={"Authorization": f"Bearer {grant.json()['access_token']}"})
        user.raise_for_status()
    profile = user.json()
    return DiscordPlayer(discord_id=str(profile["id"]), name=display_name(profile), avatar=profile["avatar"])
