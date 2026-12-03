import httpx
import pytest

from retrospeedlab.addresses import API_URL
from retrospeedlab.docs_site import live, macros
from retrospeedlab.docs_site.cells import Bar, Column, Pill, Table
from retrospeedlab.docs_site.render import RESTING, table_html
from retrospeedlab.engine.collection import GAMES_COLLECTION, load_collection


def api(transport: httpx.MockTransport) -> live.Api:
    return live.Api(httpx.Client(base_url=API_URL, transport=transport))


def test_the_games_table_lists_every_game_of_the_collection() -> None:
    lines = macros.games_table().splitlines()
    games = load_collection(GAMES_COLLECTION).games
    assert lines[0] == "| # | Title | Genre | Version |"
    assert len(lines) == len(games) + 2
    assert lines[2] == f"| {games[0].number} | {games[0].title} | {games[0].genre} | {games[0].version} |"


def test_an_api_that_is_down_rests_every_number_and_is_asked_once(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []

    def refuse(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.path)
        raise httpx.ConnectError("refused", request=request)

    monkeypatch.setattr(macros, "API", api(httpx.MockTransport(refuse)))

    assert macros.analytics_table("lake-layers") == f'<p class="live-quiet">{RESTING}</p>'
    assert macros.analytics_table("stream") == f'<p class="live-quiet">{RESTING}</p>'
    assert macros.analytics_tiles().count("Back with the API") == len(macros.TILES)
    assert "resting" in macros.tech_stack_numbers()
    assert asked.count("/lakehouse/platform") == 1


def test_an_answer_the_build_cannot_read_rests_too(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(macros, "API", api(httpx.MockTransport(lambda _: httpx.Response(200, json=[]))))
    assert "resting" in macros.tech_stack_numbers()


def test_an_unknown_table_fails_the_build() -> None:
    with pytest.raises(KeyError, match="No live table is called charts"):
        macros.analytics_table("charts")


def test_a_table_renders_its_takeaway_cells_pills_bars_and_note_as_escaped_html() -> None:
    table = Table(
        [Column("Run", False), Column("Status", False), Column("Duration", True)],
        [["<hourly>", Pill("succeeded", "good"), Bar("2 min", 0.5)]],
        "No run yet.",
        "All of the last 1 run succeeded.",
        "Costs are at API prices.",
    )
    html = table_html(table)
    assert html.startswith('<div class="live"><p class="live-takeaway">All of the last 1 run succeeded.</p>')
    assert "<td>&lt;hourly&gt;</td>" in html
    assert '<span class="live-pill good">succeeded</span>' in html
    assert 'style="width: 50.0%"' in html and '<td class="numeric">' in html
    assert html.endswith('<p class="live-quiet">Costs are at API prices.</p></div>')
    assert table_html(Table(table.columns, [], "No run yet.", None, None)) == (
        '<div class="live"><p class="live-quiet">No run yet.</p></div>'
    )
