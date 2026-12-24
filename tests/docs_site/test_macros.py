import httpx
import pytest

from retrospeedlab.addresses import API_URL
from retrospeedlab.docs_site import live, macros
from retrospeedlab.docs_site.facts import RECORDS_RESTING
from retrospeedlab.engine.collection import GAMES_COLLECTION, load_collection


def api(transport: httpx.MockTransport) -> live.Api:
    return live.Api(httpx.Client(base_url=API_URL, transport=transport))


def test_the_games_table_lists_every_game_of_the_collection() -> None:
    lines = macros.games_table().splitlines()
    games = load_collection(GAMES_COLLECTION).games
    assert lines[0] == "| # | Title | Genre | Version |"
    assert len(lines) == len(games) + 2
    assert lines[2] == f"| {games[0].number} | {games[0].title} | {games[0].genre} | {games[0].version} |"


def test_an_api_that_is_down_rests_the_records_and_is_asked_once(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []

    def refuse(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.path)
        raise httpx.ConnectError("refused", request=request)

    monkeypatch.setattr(macros, "API", api(httpx.MockTransport(refuse)))

    assert RECORDS_RESTING in macros.studio_facts()
    assert RECORDS_RESTING in macros.studio_facts()
    assert asked.count("/games") == 1
