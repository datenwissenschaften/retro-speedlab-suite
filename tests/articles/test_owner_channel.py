import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.articles import weekly
from retrospeedlab.articles.api import ArticleApi
from retrospeedlab.articles.board import PAYLOADS_FILE, ArticleBoard, kept
from retrospeedlab.articles.card import Shown
from retrospeedlab.articles.settings import ArticleSettings
from retrospeedlab.articles.writer import Draft
from retrospeedlab.backend.discord.owner import SUPPRESS_EMBEDS, OwnerChannel, told

scenarios("features/owner_channel.feature")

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


@given("the owner's channel", target_fixture="world")
def owner_channel(tmp_path: Path) -> dict[str, Any]:
    told: list[tuple[str, bool]] = []
    api = FakeApi()
    board = ArticleBoard(
        lambda text, mention: told.append((text, mention)), cast(ArticleApi, api), tmp_path, RENEW_DAYS
    )
    return {"told": told, "api": api, "board": board, "folder": tmp_path}


@when("the weekly article is drafted")
def drafted(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(weekly, "brand_of", no_brand)
    monkeypatch.setattr(weekly, "written", written)
    monkeypatch.setattr(weekly, "cover", cover)
    folder = world["folder"]
    drafting = weekly.Drafting(ArticleSettings("sonnet", 1, 1, RENEW_DAYS, ()), world["api"], folder, folder, folder)
    assert weekly.upload_draft(drafting, "Draft it", {}, "") == SLUG


@then("the channel hears once that the critic reviews the draft, without a mention")
def told_once(world: dict[str, Any]) -> None:
    [(text, mention)] = world["told"]
    assert SHOWN.title in text and "critic" in text and not mention


@then("the draft's preview, Markdown, LinkedIn text and facts are in its workspace folder")
def files_kept(world: dict[str, Any]) -> None:
    folder = world["folder"] / SLUG
    assert {f"{SLUG}.md", "linkedin.txt", "facts.json", "preview.html", "cover.jpg"} <= {
        path.name for path in folder.iterdir()
    }


@given("a draft the board follows")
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


@then("the channel heard the draft, the dry run and the published article with its link, once each")
def followed(world: dict[str, Any]) -> None:
    texts = [text for text, mention in world["told"] if not mention]
    assert len(texts) == 3
    assert "critic" in texts[0] and "Dry run" in texts[1]
    assert "Published" in texts[2] and "[Blog](<https://b>)" in texts[2]
    world["board"].poll()
    assert len(world["told"]) == 3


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


@then("the owner is mentioned once with the LinkedIn sign-in to renew")
def renew_told(world: dict[str, Any]) -> None:
    [(text, mention)] = world["told"]
    assert mention and "/articles/linkedin/connect" in text


@when(parsers.parse("the owner renews LinkedIn for {days:d} days and the board looks"))
def renewed(world: dict[str, Any], days: int) -> None:
    expires_once(world, days)


@then("nothing more is told")
def nothing_more(world: dict[str, Any]) -> None:
    assert len(world["told"]) == 1


@when(parsers.parse("the backend reports the article {status} with the error {error}"))
def reported(world: dict[str, Any], status: str, error: str) -> None:
    world["api"].status = {**STATE, "status": status, "error": None if error == "none" else error}


@then(parsers.parse('the last line the channel heard is "{line}"'))
def last_line(world: dict[str, Any], line: str) -> None:
    assert world["told"][-1] == (line, False)


@when("the backend tells the owner's channel a line with a link, with and without a mention", target_fixture="bodies")
def bodies() -> list[dict[str, object]]:
    owner = OwnerChannel("token", "channel", "owner")
    return [told(owner, "Read it at https://www.retrospeedlab.com/blog", mention) for mention in (True, False)]


@then("neither post shows a link preview")
def no_preview(bodies: list[dict[str, object]]) -> None:
    assert [body["flags"] for body in bodies] == [SUPPRESS_EMBEDS, SUPPRESS_EMBEDS]
