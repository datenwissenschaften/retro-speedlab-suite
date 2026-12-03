from typing import Any

import httpx


def bugsink_client(api: str, token: str, timeout_seconds: float) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=api, headers={"Authorization": f"Bearer {token}"}, timeout=timeout_seconds)


async def every_page(client: httpx.AsyncClient, path: str, params: dict[str, str | int]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    while True:
        page = (await client.get(path, params=params)).raise_for_status().json()
        results.extend(page["results"])
        if page["next"] is None:
            return results
        params = {**params, "cursor": httpx.URL(page["next"]).params["cursor"]}
