import re

import httpx

from retrospeedlab.retry import transient_retry

from ..oauth.session import OAuthSession

HELIX_BASE = "https://api.twitch.tv/helix"
REQUEST_TIMEOUT_SECONDS = 10.0
SEARCH_RESULTS = 100
NOT_NAME = re.compile(r"[^0-9a-z]")


async def helix_client(session: OAuthSession) -> httpx.AsyncClient:
    headers = {"Authorization": f"Bearer {await session.token()}", "Client-Id": session.client.client_id}
    return httpx.AsyncClient(base_url=HELIX_BASE, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS)


@transient_retry
async def send(client: httpx.AsyncClient, method: str, path: str, params: dict, body: dict | None) -> httpx.Response:
    response = await client.request(method, path, params=params, json=body)
    response.raise_for_status()
    return response


async def broadcaster_id(client: httpx.AsyncClient) -> str:
    return (await send(client, "GET", "/users", {}, None)).json()["data"][0]["id"]


def _same_name(left: str, right: str) -> bool:
    return NOT_NAME.sub("", left.lower()) == NOT_NAME.sub("", right.lower())


async def _category_named(client: httpx.AsyncClient, name: str) -> str | None:
    games = (await send(client, "GET", "/games", {"name": name}, None)).json()["data"]
    if games:
        return games[0]["id"]
    params = {"query": name, "first": SEARCH_RESULTS}
    found = (await send(client, "GET", "/search/categories", params, None)).json()["data"]
    return next((category["id"] for category in found if _same_name(category["name"], name)), None)


async def category_id(client: httpx.AsyncClient, name: str) -> str:
    found = await _category_named(client, name)
    if found is None:
        raise LookupError(f"Twitch has no {name!r} category")
    return found


async def update_channel(
    client: httpx.AsyncClient, broadcaster: str, title: str, game_id: str, tags: list[str]
) -> None:
    body = {"title": title, "game_id": game_id, "tags": tags}
    await send(client, "PATCH", "/channels", {"broadcaster_id": broadcaster}, body)


async def update_bio(client: httpx.AsyncClient, bio: str) -> None:
    await send(client, "PUT", "/users", {"description": bio}, None)
