import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.articles import weekly
from retrospeedlab.articles.api import ArticleApi
from retrospeedlab.articles.board import PAYLOADS_FILE, ArticleBoard, card_of, kept
from retrospeedlab.articles.card import Shown
from retrospeedlab.articles.settings import ArticleSettings
from retrospeedlab.articles.writer import Draft
from tests.console_server import ConsoleServer

scenarios("features/console.feature")

SLUG = "small-files-slow-uplink"
SHOWN = Shown("Small files, slow uplink", "How compaction cut the hourly chain.", "L" * 2800, 1500)
STATE: dict[str, Any] = {
    "status": "draft",
    "error": None,
    "blog_url": None,
    "linkedin_url": None,
    "devto_url": None,
    "payloads": None,
}
COVER = b"jpeg"
DRAFT = Draft(SLUG, SHOWN.title, SHOWN.description, ["spark"], "a", "p", "## Chain\n\nText", "LinkedIn text", {})
CARD = card_of(SLUG)
RENEW_DAYS = 7


class FakeApi:
    def __init__(self) -> None:
        self.status: dict[str, Any] = dict(STATE)
        self.expires: datetime | None = None
        self.uploaded: list[str] = []

    def upload(self, slug: str, body: dict[str, Any]) -> None:
        self.uploaded.append(slug)

    def state(self, slug: str) -> dict[str, Any]:
        return self.status

    def titles(self) -> list[str]:
        return []

    def linkedin(self) -> dict[str, Any]:
        return {"connected": self.expires is not None, "expires": self.expires and self.expires.isoformat()}


def no_brand(mirror: Path) -> None:
    return None


def written(settings: ArticleSettings, cwd: Path, request: str) -> Draft:
    return DRAFT


def cover(description: str, brand: None) -> bytes:
    return COVER


@given("the owner's console", target_fixture="world")
def owner_console(tmp_path: Path) -> dict[str, Any]:
    server, api = ConsoleServer(), FakeApi()
    board = ArticleBoard(server.console(), cast(ArticleApi, api), tmp_path, RENEW_DAYS)
    return {"server": server, "api": api, "board": board, "folder": tmp_path}


@when("the weekly article is drafted")
def drafted(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(weekly, "brand_of", no_brand)
    monkeypatch.setattr(weekly, "written", written)
    monkeypatch.setattr(weekly, "cover", cover)
    folder = world["folder"]
    drafting = weekly.Drafting(ArticleSettings("sonnet", 1, 1, RENEW_DAYS, ()), world["api"], folder, folder, folder)
    assert weekly.upload_draft(drafting, "Draft it", {}, "") == SLUG


@then("the console shows a card for the draft that needs no click")
def card_without_click(world: dict[str, Any]) -> None:
    server = world["server"]
    shown = server.cards[CARD]
    assert server.puts(CARD) == 1
    assert shown["title"] == f"Article · {SHOWN.title}" and not shown["notify"]
    assert '"event"' not in json.dumps(shown["components"]) and "critic" in json.dumps(shown["components"])


@then("the draft's preview, Markdown, LinkedIn text and facts are in its workspace folder")
def files_kept(world: dict[str, Any]) -> None:
    folder = world["folder"] / SLUG
    assert {f"{SLUG}.md", "linkedin.txt", "facts.json", "preview.html", "cover.jpg"} <= {
        path.name for path in folder.iterdir()
    }


@given("a draft with its card")
def a_draft(world: dict[str, Any]) -> None:
    kept(world["folder"] / SLUG, SHOWN)


@when("the board looks twice at the draft")
def looks_twice(world: dict[str, Any]) -> None:
    world["board"].poll()
    world["board"].poll()


@when("the backend renders the draft in a dry run")
def rendered(world: dict[str, Any]) -> None:
    world["api"].status = {**STATE, "status": "rendered", "payloads": {"devto": {}}}


@when("the backend publishes the draft")
def published(world: dict[str, Any]) -> None:
    world["api"].status = {**STATE, "status": "published", "blog_url": "https://b"}


@then("the console got the card twice and then took it away")
def card_followed(world: dict[str, Any]) -> None:
    server = world["server"]
    assert server.puts(CARD) == 2
    assert server.requests[-1][:2] == ("DELETE", CARD) and CARD not in server.cards


@then("the dry run's payloads are in the draft's workspace folder")
def payloads_kept(world: dict[str, Any]) -> None:
    assert json.loads((world["folder"] / SLUG / PAYLOADS_FILE).read_text(encoding="utf-8")) == {"devto": {}}


@when(parsers.parse("LinkedIn expires in {days:d} days and the board looks"))
def expires_once(world: dict[str, Any], days: int) -> None:
    world["api"].expires = datetime.now(UTC) + timedelta(days=days)
    world["board"].poll()


@when(parsers.parse("LinkedIn expires in {days:d} days and the board looks twice"))
def expires_twice(world: dict[str, Any], days: int) -> None:
    expires_once(world, days)
    world["board"].poll()


@then("the console pushed one renew card that opens the LinkedIn sign-in")
def renew_card(world: dict[str, Any]) -> None:
    server = world["server"]
    [(card, shown)] = [(card, body) for method, card, body in server.requests if method == "PUT"]
    assert shown is not None and shown["notify"] and "/articles/linkedin/connect" in json.dumps(shown["components"])
    world["renew"] = card


@when(parsers.parse("the owner renews LinkedIn for {days:d} days and the board looks"))
def renewed(world: dict[str, Any], days: int) -> None:
    expires_once(world, days)


@then("the renew card is gone")
def renew_gone(world: dict[str, Any]) -> None:
    assert world["renew"] not in world["server"].cards
