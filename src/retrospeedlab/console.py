from dataclasses import dataclass
from typing import Any, Literal

import httpx

# the owner's console is repo-steward's; other services put A2UI cards into it and take the owner's actions back
CONSOLE_URL = "https://steward.retrospeedlab.com"
CONSOLE_KEY = "CONSOLE_API_KEY"
LONGEST_WAIT_SECONDS = 25
TIMEOUT_SECONDS = 60.0
GONE = 404
ROOT = "root"
BODY = "body"
LABEL = "{id}_label"

Component = dict[str, Any]
Variant = Literal["default", "primary", "borderless"]


def text(id: str, content: str, variant: Literal["caption", "body"]) -> list[Component]:
    return [{"id": id, "component": "Text", "text": content, "variant": variant}]


def labelled(id: str, label: str, variant: Variant, action: dict[str, Any]) -> list[Component]:
    button = {"id": id, "component": "Button", "child": LABEL.format(id=id), "variant": variant, "action": action}
    return [button, *text(LABEL.format(id=id), label, "body")]


def button(id: str, label: str, variant: Variant, name: str) -> list[Component]:
    return labelled(id, label, variant, {"event": {"name": name, "context": {}}})


def link(id: str, label: str, url: str) -> list[Component]:
    return labelled(id, label, "default", {"functionCall": {"@call": "openUrl", "args": {"url": url}}})


def row(id: str, items: list[list[Component]]) -> list[Component]:
    children = [item[0]["id"] for item in items]
    shown = {"id": id, "component": "Row", "children": children, "justify": "start", "align": "center"}
    return [shown, *(component for item in items for component in item)]


# each line's first component is the one the card's column shows; the rest are its children
def card(lines: list[list[Component]]) -> list[Component]:
    column = {"id": BODY, "component": "Column", "children": [line[0]["id"] for line in lines]}
    return [{"id": ROOT, "component": "Card", "child": BODY}, column, *(part for line in lines for part in line)]


@dataclass(slots=True, frozen=True)
class Action:
    id: int
    card: str
    name: str


class Console:
    def __init__(self, url: str, key: str, transport: httpx.BaseTransport) -> None:
        self.url = url
        self.headers = {"Authorization": f"Bearer {key}"}
        self.transport = transport

    def client(self) -> httpx.Client:
        return httpx.Client(base_url=self.url, headers=self.headers, timeout=TIMEOUT_SECONDS, transport=self.transport)

    def put(self, card: str, title: str, notify: bool, components: list[Component]) -> None:
        body: dict[str, Any] = {"title": title, "notify": notify, "components": components, "data": {}}
        with self.client() as console:
            console.put(f"/api/cards/{card}", json=body).raise_for_status()

    # a card the console no longer holds is already where removing it would leave it
    def remove(self, card: str) -> None:
        with self.client() as console:
            response = console.delete(f"/api/cards/{card}")
        if response.status_code != GONE:
            response.raise_for_status()

    def actions(self, wait: int) -> list[Action]:
        with self.client() as console:
            found = console.get("/api/actions", params={"wait": wait}).raise_for_status().json()
        return [Action(taken["id"], taken["card"], taken["action"]["name"]) for taken in found]

    def taken(self, action: int) -> None:
        with self.client() as console:
            console.delete(f"/api/actions/{action}").raise_for_status()
