import html
from html.parser import HTMLParser
from pathlib import Path

from retrospeedlab.arcade import itch, site

GAMES = site.site_games()
MENU = itch.index(GAMES)
ARCADE = Path(site.__file__).parent
SCRIPT = ARCADE / "menu.js"
FONT = ARCADE / "silkscreen.ttf"


class Tiles(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tiles: list[str] = []
        self.covers: list[str] = []
        self.scripts: list[str] = []
        self.in_tile = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "a" and ("class", "tile") in attrs:
            self.tiles.append(str(attributes["data-slug"]))
            self.in_tile = True
        if tag == "img" and self.in_tile:
            self.covers.append(str(attributes["src"]))
        if tag == "script":
            self.scripts.append(str(attributes["src"]))

    def handle_endtag(self, tag: str) -> None:
        self.in_tile = self.in_tile and tag != "a"


def test_the_menu_shows_every_game_as_a_tile_with_its_cover_in_number_order() -> None:
    parser = Tiles()
    parser.feed(MENU)
    slugs = [game.slug for game in GAMES]
    assert [game.number for game in GAMES] == list(range(1, len(GAMES) + 1))
    assert parser.tiles == slugs
    assert parser.covers == [f"{slug}/{site.COVER}" for slug in slugs]
    assert MENU.count('<section class="detail" hidden>') == len(GAMES)


def test_the_menu_details_name_each_game_and_its_controls() -> None:
    for game in GAMES:
        assert f"#{game.number:02d} · {html.escape(game.genre)}" in MENU
        assert f"https://games.retrospeedlab.com/{game.slug}/" in MENU
    assert '<dt class="pixel">START</dt>' in MENU


def test_the_menu_moves_with_keys_and_gamepads_and_starts_on_a() -> None:
    parser = Tiles()
    parser.feed(MENU)
    script = SCRIPT.read_text(encoding="utf-8")
    assert SCRIPT in itch.MENU_ASSETS
    assert SCRIPT.name in parser.scripts
    assert all(key in script for key in ("ArrowUp", "KeyW", "KeyD", "Enter", "Space", "KeyX"))
    assert all(part in script for part in ("getGamepads", "gamepadconnected", "pad.axes", "0: 'start'"))


def test_the_menu_font_ships_with_its_licence() -> None:
    licences = (site.NOTICES / "index.html").read_text(encoding="utf-8")
    assert FONT in itch.MENU_ASSETS
    assert "Silkscreen" in licences
    assert "SIL OPEN FONT LICENSE Version 1.1" in (site.NOTICES / "silkscreen.txt").read_text(encoding="utf-8")
    assert f"url({FONT.name})" in MENU


def test_every_menu_tile_reads_the_unlock_the_browser_keeps_under_its_slug() -> None:
    assert [itch.menu_fields(game)["unlock"] for game in GAMES] == [f"speedlab.unlocked.{game.slug}" for game in GAMES]


def test_the_itch_page_text_tags_every_own_link_and_names_every_game() -> None:
    text = itch.page(GAMES)
    assert "utm_source=itch&amp;utm_campaign=pack&amp;utm_content=page" in text
    assert 'href="https://www.retrospeedlab.com"' not in text
    assert 'href="https://games.retrospeedlab.com"' not in text
    assert all(html.escape(game.title) in text for game in GAMES)


def test_the_itch_page_text_says_phones_play_by_touch() -> None:
    text = itch.page(GAMES)
    assert "touch screen" in text
    assert "physical buttons" not in text
