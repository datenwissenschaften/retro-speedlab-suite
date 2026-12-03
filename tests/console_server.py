import json
from typing import Any

import httpx

from retrospeedlab.console import Console

CARDS = "/api/cards/"
ACTIONS = "/api/actions"


# repo-steward's producer API as the suite's services see it: cards in, the owner's actions out
class ConsoleServer:
    def __init__(self) -> None:
        self.requests: list[tuple[str, str, dict[str, Any] | None]] = []
        self.cards: dict[str, dict[str, Any]] = {}
        self.actions: list[dict[str, Any]] = []

    def console(self) -> Console:
        return Console("https://steward.example", "console-key", httpx.MockTransport(self.answer))

    def press(self, card: str, name: str) -> None:
        number = len(self.requests) + len(self.actions) + 1
        self.actions.append({"id": number, "card": card, "action": {"name": name, "context": {}}})

    def answer(self, request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer console-key"
        path = request.url.path
        if path == ACTIONS:
            return httpx.Response(200, json=self.actions)
        if path.startswith(f"{ACTIONS}/"):
            taken = int(path.removeprefix(f"{ACTIONS}/"))
            kept = [action for action in self.actions if action["id"] != taken]
            found, self.actions = len(kept) != len(self.actions), kept
            return httpx.Response(204 if found else 404)
        card = path.removeprefix(CARDS)
        body = json.loads(request.content) if request.content else None
        self.requests.append((request.method, card, body))
        if request.method == "PUT" and body is not None:
            self.cards[card] = body
            return httpx.Response(204)
        return httpx.Response(204 if self.cards.pop(card, None) is not None else 404)

    def puts(self, card: str) -> int:
        return sum(method == "PUT" and found == card for method, found, _ in self.requests)

    def shown(self, card: str) -> str:
        return json.dumps(self.cards[card]["components"])
