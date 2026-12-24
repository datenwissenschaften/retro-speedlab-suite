import httpx
import msgspec

from retrospeedlab.docs_site.payloads import Game

UNREADABLE = (httpx.HTTPError, msgspec.ValidationError)


class Api:
    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        self._answers: dict[str, bytes | httpx.HTTPError] = {}

    def answer(self, path: str) -> bytes:
        if path not in self._answers:
            self._answers[path] = self._ask(path)
        found = self._answers[path]
        if isinstance(found, httpx.HTTPError):
            raise found
        return found

    def _ask(self, path: str) -> bytes | httpx.HTTPError:
        try:
            return self._client.get(path).raise_for_status().content
        except httpx.HTTPError as failure:
            return failure


def games(api: Api) -> list[Game]:
    return msgspec.json.decode(api.answer("/games"), type=list[Game])
