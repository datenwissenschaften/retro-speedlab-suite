import asyncio

import httpx
import respx

from retrospeedlab.bugsink import bugsink_client, every_page

API = "https://bugs.example.com/api/canonical/0"
PAGES = [
    {"results": [{"id": "a"}], "next": f"{API}/issues/?cursor=c2&project=3"},
    {"results": [{"id": "b"}], "next": None},
]


@respx.mock
def test_every_page_follows_the_cursor_and_keeps_the_query() -> None:
    seen: list[httpx.Request] = []

    def page(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=PAGES[len(seen) - 1])

    respx.get(f"{API}/issues/").mock(side_effect=page)

    async def listed() -> list[str]:
        async with bugsink_client(API, "token", 5.0) as client:
            return [issue["id"] for issue in await every_page(client, "/issues/", {"project": 3})]

    assert asyncio.run(listed()) == ["a", "b"]
    assert [dict(request.url.params) for request in seen] == [{"project": "3"}, {"project": "3", "cursor": "c2"}]
    assert seen[0].headers["authorization"] == "Bearer token"
