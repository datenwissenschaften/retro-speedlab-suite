import json

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.main import app
from retrospeedlab.backend.narration.openrouter import COMPLETIONS_URL
from retrospeedlab.backend.reports import card, router

OPENROUTER = {"api_key": "key", "model": "anthropic/claude-haiku-5.5"}
UPLOAD = {"X-API-Key": "upload-key"}
GAME = "pixel-pilgrim"
REPORT = {
    "title": "Pixel Pilgrim",
    "text": "# Lab run\n\nTower2 failed twice; the search entered in 1709 frames.",
}
CARD = (
    "Tower 2 blocks the search\n"
    "The search failed twice to leave Tower 2.\n"
    "Its way in took 1709 frames.\n"
    "Next, the team finds what ends the attempts."
)

client = TestClient(app)


def written(text: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": text}}]})


@pytest.fixture(autouse=True)
def tables(monkeypatch: pytest.MonkeyPatch) -> None:
    Base.metadata.create_all(engine)
    monkeypatch.setattr(router, "OPENROUTER", OPENROUTER)
    monkeypatch.setattr(router, "live_game", lambda: GAME)


@respx.mock
def test_a_lab_report_becomes_a_card_with_a_headline_and_three_lines() -> None:
    respx.post(COMPLETIONS_URL).mock(return_value=written(CARD))

    response = client.put(f"/reports/{GAME}/2026-10-29T2320.md", json=REPORT, headers=UPLOAD)
    shown = [report for report in client.get("/reports").json() if report["name"] == "2026-10-29T2320.md"]

    assert response.status_code == 200
    assert shown[0]["headline"] == "Tower 2 blocks the search"
    assert shown[0]["lines"][1] == "Its way in took 1709 frames."


@respx.mock
def test_the_card_does_not_show_the_labels_the_model_puts_before_its_lines() -> None:
    lines = CARD.splitlines()
    labelled = f'Headline: "{lines[0]}"\nLine 2: {lines[1]}\nline 3: {lines[2]}\nLine 4: {lines[3]}'
    respx.post(COMPLETIONS_URL).mock(return_value=written(labelled))

    client.put(f"/reports/{GAME}/2026-10-29T2325.md", json=REPORT, headers=UPLOAD)
    shown = [report for report in client.get("/reports").json() if report["name"] == "2026-10-29T2325.md"]

    assert shown[0]["headline"] == lines[0]
    assert shown[0]["lines"] == lines[1:]


@respx.mock
def test_a_card_in_the_wrong_shape_is_written_once_more() -> None:
    respx.post(COMPLETIONS_URL).mock(side_effect=[written("\n".join(CARD.splitlines()[:3])), written(CARD)])

    response = client.put(f"/reports/{GAME}/2026-10-29T2335.md", json=REPORT, headers=UPLOAD)

    assert response.status_code == 200
    assert response.json()["headline"] == "Tower 2 blocks the search"


@respx.mock
def test_a_card_with_more_lines_than_the_card_has_is_rewritten_to_the_card_instead_of_refused() -> None:
    crowded = f"{CARD}\nThe team also checked every replay."

    def answer(request: httpx.Request) -> httpx.Response:
        system = json.loads(request.content)["messages"][0]["content"]
        return written(CARD if system == card.reshape_system() else crowded)

    completions = respx.post(COMPLETIONS_URL).mock(side_effect=answer)

    response = client.put(f"/reports/{GAME}/2026-10-29T2333.md", json=REPORT, headers=UPLOAD)

    assert response.status_code == 200
    assert response.json()["lines"] == CARD.splitlines()[1:]
    assert completions.call_count == 2


@respx.mock
def test_a_card_line_longer_than_the_card_allows_is_shortened_instead_of_refused() -> None:
    long = "The search failed twice to leave Tower 2, " + "and the team kept reading the attempts closely, " * 4
    shortened = "The search failed twice to leave Tower 2."
    lines = CARD.splitlines()
    rambling = "\n".join([lines[0], long, *lines[2:]])
    completions = respx.post(COMPLETIONS_URL).mock(side_effect=[written(rambling), written(shortened)])

    response = client.put(f"/reports/{GAME}/2026-10-29T2332.md", json=REPORT, headers=UPLOAD)

    assert len(long) > card.LINE_LIMIT
    assert response.status_code == 200
    assert response.json()["lines"] == lines[1:]
    assert completions.call_count == 2


@respx.mock
def test_a_card_with_an_invented_number_is_refused_so_the_report_is_uploaded_again_later() -> None:
    respx.post(COMPLETIONS_URL).mock(return_value=written(CARD.replace("1709", "1500")))

    response = client.put(f"/reports/{GAME}/2026-10-29T2330.md", json=REPORT, headers=UPLOAD)

    assert response.status_code == 503
    assert "numbers that are not in the data" in response.json()["detail"]


@respx.mock
def test_a_card_drafted_in_the_answer_is_refused_so_the_report_is_uploaded_again_later() -> None:
    drafted = f'Line 1 headline: "Tower 2 blocks the search" (25 chars). Good.\n\n{CARD}'
    respx.post(COMPLETIONS_URL).mock(return_value=written(drafted))

    assert client.put(f"/reports/{GAME}/2026-10-29T2331.md", json=REPORT, headers=UPLOAD).status_code == 503


def test_report_cards_need_openrouter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(router, "OPENROUTER", None)

    assert client.put(f"/reports/{GAME}/2026-10-29T2340.md", json=REPORT, headers=UPLOAD).status_code == 503
