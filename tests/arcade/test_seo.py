import json
import xml.etree.ElementTree as ElementTree
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.arcade import seo
from retrospeedlab.arcade.site import highscore, index, retitled, site_games

scenarios("features/seo.feature")

GAMES = site_games()
PIP = next(game for game in GAMES if game.slug == "comet_courier")
GAMES_HOME = "https://games.retrospeedlab.com/"
WWW_HOST = "www.retrospeedlab.com"
ORGANIZATION = {"@id": "https://www.retrospeedlab.com/#organization"}
TITLE_LIMIT = 60
SITEMAP = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ENGINE_PAGE = '<!doctype html>\n<meta charset="utf-8">\n<title>Pip Express</title>\n<script src="x.js"></script>\n'


class Page(HTMLParser):
    def __init__(self, markup: str) -> None:
        super().__init__()
        self.titles: list[str] = []
        self.meta: dict[str, str] = {}
        self.links: dict[str, str] = {}
        self.anchors: list[tuple[str, str]] = []
        self.images: list[dict[str, str | None]] = []
        self.data: list[dict[str, Any]] = []
        self._in: str | None = None
        self._text = ""
        self._href = ""
        self.feed(markup)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        found = dict(attrs)
        if tag == "meta" and "content" in found:
            self.meta[str(found.get("name") or found.get("property"))] = str(found["content"])
        if tag == "link":
            self.links[str(found["rel"])] = str(found["href"])
        if tag == "img":
            self.images.append(found)
        if tag in ("title", "a") or (tag == "script" and found.get("type") == "application/ld+json"):
            self._in, self._text, self._href = tag, "", str(found.get("href"))

    def handle_data(self, data: str) -> None:
        self._text += data

    def handle_endtag(self, tag: str) -> None:
        if self._in != tag:
            return
        if tag == "title":
            self.titles.append(self._text)
        if tag == "a":
            self.anchors.append((self._href, self._text.strip()))
        if tag == "script":
            self.data.append(json.loads(self._text))
        self._in = None

    def typed(self, kind: str) -> list[dict[str, Any]]:
        return [item for item in self.data if item["@type"] == kind]


@pytest.fixture
def built() -> dict[str, Any]:
    return {}


@given("a game page with the engine's title", target_fixture="page_file")
def engine_page(tmp_path: Path) -> Path:
    page = tmp_path / "index.html"
    page.write_text(ENGINE_PAGE, encoding="utf-8")
    return page


@given("a game page without a title", target_fixture="page_file")
def untitled_page(tmp_path: Path) -> Path:
    page = tmp_path / "index.html"
    page.write_text(ENGINE_PAGE.replace("<title>Pip Express</title>\n", ""), encoding="utf-8")
    return page


@when("the index is built")
def index_built(built: dict[str, Any]) -> None:
    built["page"] = Page(index(GAMES))


@when("the head of Pip Express is built")
def game_head_built(built: dict[str, Any]) -> None:
    built["page"] = Page(seo.game_head(PIP))


@when("the head of Pip Express replaces it")
def head_replaced(page_file: Path) -> None:
    retitled(page_file, seo.game_head(PIP))


@when("the highscore panel of Pip Express is built")
def highscore_built(built: dict[str, Any]) -> None:
    built["page"] = Page(highscore(PIP))


@when("robots.txt is written")
def robots_written(built: dict[str, Any]) -> None:
    built["text"] = seo.robots()


@when("the sitemap is written")
def sitemap_written(built: dict[str, Any]) -> None:
    built["text"] = seo.sitemap(GAMES)


@when("llms.txt is written")
def llms_written(built: dict[str, Any]) -> None:
    built["text"] = seo.llms(GAMES)


@then("its title is at most 60 characters and names RetroSpeedLab24")
def short_title(built: dict[str, Any]) -> None:
    [title] = built["page"].titles
    assert len(title) <= TITLE_LIMIT and "RetroSpeedLab24" in title


@then(parsers.parse("it is canonical at {url} with an Open Graph and Twitter card image"))
def index_canonical(built: dict[str, Any], url: str) -> None:
    page = built["page"]
    assert page.links["canonical"] == url == page.meta["og:url"]
    assert page.meta["og:image"].startswith(GAMES_HOME) and page.meta["og:image"].endswith("/cover.png")
    assert page.meta["twitter:card"] == "summary_large_image"
    assert page.meta["twitter:image"] == page.meta["og:image"]
    assert page.meta["og:title"] and page.meta["og:description"] == page.meta["description"]


@then("its structured data is a WebSite and an ItemList with a VideoGame for every game")
def index_data(built: dict[str, Any]) -> None:
    page = built["page"]
    assert page.typed("WebSite")[0]["url"] == GAMES_HOME
    [listed] = page.typed("ItemList")
    games = [item["item"] for item in listed["itemListElement"]]
    assert [game["@type"] for game in games] == ["VideoGame"] * len(GAMES)
    assert [game["url"] for game in games] == [f"{GAMES_HOME}{game.slug}/" for game in GAMES]
    built["games"] = games


@then("every VideoGame is published by the RetroSpeedLab organization and points to its page on www")
def published(built: dict[str, Any]) -> None:
    for game, listed in zip(GAMES, built["games"], strict=True):
        assert listed["publisher"] == listed["author"] == ORGANIZATION
        assert listed["sameAs"] == f"https://www.retrospeedlab.com/games/{game.slug}"
        assert listed["datePublished"] == game.released.isoformat() and listed["version"] == game.version
        assert listed["gamePlatform"] == "Web browser" and listed["playMode"] == "SinglePlayer"


@then(parsers.parse('its title is "{title}"'))
def game_title(built: dict[str, Any], title: str) -> None:
    assert built["page"].titles == [title]


@then("its description is the game's pitch")
def pitch_description(built: dict[str, Any]) -> None:
    assert built["page"].meta["description"] == PIP.pitch


@then(parsers.parse("it is canonical at {url} with its cover as the card image"))
def game_canonical(built: dict[str, Any], url: str) -> None:
    page = built["page"]
    assert page.links["canonical"] == url == page.meta["og:url"]
    assert page.meta["og:image"] == page.meta["twitter:image"] == f"{url}cover.png"


@then("its structured data is a VideoGame and a BreadcrumbList from the games home to the game")
def game_data(built: dict[str, Any]) -> None:
    page = built["page"]
    [game] = page.typed("VideoGame")
    assert game["name"] == PIP.title and game["genre"] == PIP.genre and game["publisher"] == ORGANIZATION
    [crumbs] = page.typed("BreadcrumbList")
    assert [crumb["item"] for crumb in crumbs["itemListElement"]] == [GAMES_HOME, f"{GAMES_HOME}comet_courier/"]
    assert [crumb["position"] for crumb in crumbs["itemListElement"]] == [1, 2]


@then(parsers.parse('the page has one title, "{title}"'))
def one_title(page_file: Path, title: str) -> None:
    assert Page(page_file.read_text(encoding="utf-8")).titles == [title]


@then("replacing its head fails")
def refused(page_file: Path) -> None:
    with pytest.raises(ValueError, match="title"):
        retitled(page_file, seo.game_head(PIP))


@then(parsers.parse("it allows {crawlers}"))
def allows(built: dict[str, Any], crawlers: str) -> None:
    groups = built["text"].split("\n\n")
    for crawler in crawlers.replace(" and ", ", ").split(", "):
        assert f"User-agent: {crawler}\nAllow: /" in groups
    assert "User-agent: *\nAllow: /" in groups
    assert "Disallow" not in built["text"]


@then(parsers.parse("it names the sitemap at {url}"))
def names_sitemap(built: dict[str, Any], url: str) -> None:
    assert f"Sitemap: {url}" in built["text"].splitlines()


@then("it lists https://games.retrospeedlab.com/ and every game page with its release date")
def sitemap_lists(built: dict[str, Any]) -> None:
    urls = ElementTree.fromstring(built["text"]).findall(f"{SITEMAP}url")
    listed = {url.findtext(f"{SITEMAP}loc"): url.findtext(f"{SITEMAP}lastmod") for url in urls}
    assert GAMES_HOME in listed
    for game in GAMES:
        assert listed[f"{GAMES_HOME}{game.slug}/"] == game.released.isoformat()


@then("it starts with a title and a one-paragraph summary")
def llms_head(built: dict[str, Any]) -> None:
    lines = built["text"].splitlines()
    assert lines[0].startswith("# ") and lines[1] == "" and lines[2].startswith("> ")


@then("it links every game page with its pitch, the website and the docs")
def llms_links(built: dict[str, Any]) -> None:
    text = built["text"]
    for game in GAMES:
        assert f"- [{game.title}]({GAMES_HOME}{game.slug}/): {game.pitch}" in text
    assert "](https://www.retrospeedlab.com" in text and "](https://docs.retrospeedlab.com" in text


def www_hrefs(built: dict[str, Any]) -> list[str]:
    page: Page = built["page"]
    return [href for href, _ in page.anchors if urlsplit(href).hostname == WWW_HOST]


def tags(href: str) -> dict[str, str]:
    return {name: values[0] for name, values in parse_qs(urlsplit(href).query).items()}


@then("every link to www.retrospeedlab.com carries utm_source=games, utm_medium=site and utm_campaign=games")
def index_tags(built: dict[str, Any]) -> None:
    hrefs = www_hrefs(built)
    assert hrefs
    for href in hrefs:
        found = tags(href)
        assert (found["utm_source"], found["utm_medium"], found["utm_campaign"]) == ("games", "site", "games")
        assert found["utm_content"]


@then("it links the game's page on www with utm_campaign=game-comet_courier")
def panel_tags(built: dict[str, Any]) -> None:
    [href] = www_hrefs(built)
    assert urlsplit(href).path == "/games/comet_courier"
    assert tags(href)["utm_campaign"] == "game-comet_courier" and tags(href)["utm_source"] == "games"


@then("the first cover is eager with a high fetch priority and every other cover is lazy")
def covers(built: dict[str, Any]) -> None:
    first, *rest = built["page"].images
    assert first["loading"] == "eager" and first["fetchpriority"] == "high"
    assert all(image["loading"] == "lazy" and "fetchpriority" not in image for image in rest)


@then("the account link has a text")
def account_text(built: dict[str, Any]) -> None:
    assert all(text for _, text in built["page"].anchors)
