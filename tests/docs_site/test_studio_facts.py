import httpx
import pytest
from pytest_bdd import given, scenarios, then, when

from retrospeedlab.addresses import API_URL
from retrospeedlab.docs_site import live, macros
from retrospeedlab.engine.collection import GAMES_COLLECTION, load_collection

scenarios("features/studio_facts.feature")

GAMES = [
    {"slug": "drumfort", "title": "Drumfort", "run": {"won": True, "seconds": 191.8}},
    {"slug": "blinkwisp", "title": "Blinkwisp", "run": {"won": True, "seconds": 463.2}},
    {"slug": "comet_courier", "title": "Pip Express", "run": {"won": False, "seconds": 120.5}},
]


def serve(monkeypatch: pytest.MonkeyPatch, answer: httpx.MockTransport) -> None:
    monkeypatch.setattr(macros, "API", live.Api(httpx.Client(base_url=API_URL, transport=answer)))


def refuse(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("refused", request=request)


@given("the API lists Drumfort beaten in 191.8 seconds, Blinkwisp beaten in 463.2 seconds and Pip Express not beaten")
def three_games(monkeypatch: pytest.MonkeyPatch) -> None:
    serve(monkeypatch, httpx.MockTransport(lambda _: httpx.Response(200, json=GAMES)))


@given("the API cannot be reached")
def api_down(monkeypatch: pytest.MonkeyPatch) -> None:
    serve(monkeypatch, httpx.MockTransport(refuse))


@when("the docs build the studio facts", target_fixture="facts")
def build_facts() -> str:
    return macros.studio_facts()


@then("the facts name RetroSpeedLab, a game studio run by AI agents, by Dr. Franke Datenwissenschaften OÜ")
def names_the_studio(facts: str) -> None:
    assert "RetroSpeedLab" in facts
    assert "a game studio run by AI agents" in facts
    assert "Dr. Franke Datenwissenschaften OÜ" in facts


@then("the facts count every game of the collection")
def counts_the_collection(facts: str) -> None:
    assert f"{len(load_collection(GAMES_COLLECTION).games)} original 8-bit games" in facts


@then("the facts say I have beaten 2 of my 3 games from power-on")
def counts_the_beaten(facts: str) -> None:
    assert "I have beaten 2 of my 3 games from power-on" in facts


@then("the facts name the fastest full run, Drumfort in 3:11.80")
def names_the_fastest(facts: str) -> None:
    assert "Drumfort in 3:11.80" in facts


@then("the website link carries the docs UTM tags")
def tagged_link(facts: str) -> None:
    assert "https://www.retrospeedlab.com/?utm_source=docs&utm_medium=site&utm_campaign=docs&utm_content=facts" in facts


@then("the facts say the live record numbers are resting")
def resting(facts: str) -> None:
    assert "My live record numbers are resting right now" in facts
