from html.parser import HTMLParser
from pathlib import Path

import pytest

from retrospeedlab.arcade import itch, site
from retrospeedlab.engine.launcher import PYODIDE_VERSION, PYXEL_VERSION

COPYRIGHT = "© 2026 Dr. Franke Datenwissenschaften OÜ"
DISCORD = "https://discord.gg/hUgbGhh4w"
LICENCE_LINKS = ["licenses/LICENSE.txt", DISCORD, "licenses/index.html"]
GAMES = site.site_games()


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.links += [str(value) for name, value in attrs if tag == "a" and name == "href"]


def links(page: str) -> list[str]:
    parser = Links()
    parser.feed(page)
    return parser.links


@pytest.mark.parametrize("page", [site.index(GAMES), itch.index(GAMES)], ids=["site", "itch"])
def test_the_start_page_footer_names_the_copyright_licence_source_offer_and_notices(page: str) -> None:
    footer = page[page.index("<footer>") :]
    assert COPYRIGHT in footer
    assert "Licensed under" in footer
    assert "source code" in footer
    assert all(link in links(footer) for link in LICENCE_LINKS)
    assert "· gamepads and touch screens work too</p>" in page


def test_the_notices_ship_with_the_gpl_text_and_every_linked_licence(tmp_path: Path) -> None:
    site.copy_notices(tmp_path)
    notices = tmp_path / site.NOTICES.name
    page = (notices / "index.html").read_text(encoding="utf-8")
    local = [link for link in links(page) if "://" not in link and not link.startswith("..")]
    assert (notices / site.LICENSE_TEXT).read_text(encoding="utf-8") == site.LICENSE.read_text(encoding="utf-8")
    assert site.LICENSE_TEXT in local
    assert [link for link in local if not (notices / link).is_file()] == []
    assert {path.name for path in site.NOTICES.iterdir()} - {"index.html"} == set(local) - {site.LICENSE_TEXT}
    assert f"Pyxel {PYXEL_VERSION}" in page
    assert f"Pyodide {PYODIDE_VERSION}" in page


@pytest.mark.parametrize("notice", [site.LICENSE, site.NOTICES / "index.html"])
def test_every_shipped_licence_notice_names_the_company_as_copyright_holder_under_mit(notice: Path) -> None:
    text = notice.read_text(encoding="utf-8")
    assert "Dr. Franke Datenwissenschaften OÜ" in text and "MIT" in text
