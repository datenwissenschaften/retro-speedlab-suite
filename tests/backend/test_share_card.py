import base64
from collections.abc import Iterator
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.backend.highscores import router as highscores
from retrospeedlab.backend.share import router as share

from .test_highscores import GAME_URL, ai_won, client, published_games, won_run
from .test_share import card_size, cover_png, meta

scenarios("features/share_card.feature")

SHARE_PATH = "/share/comet_courier"
BOARDS_URL = "https://www.retrospeedlab.com/boards"


@pytest.fixture(autouse=True)
def shareable() -> Iterator[None]:
    highscores.submissions.storage.reset()
    share.covers.clear()
    share.cards.clear()
    with published_games() as mock:
        mock.get(f"{GAME_URL}/cover.png").mock(return_value=httpx.Response(200, content=cover_png()))
        yield


def forwarded(page: httpx.Response) -> tuple[str, dict[str, str]]:
    link = urlsplit(meta(page.text, "refresh").removeprefix("0; url="))
    query = {name: values[0] for name, values in parse_qs(link.query).items()}
    return f"{link.scheme}://{link.netloc}{link.path}", query


def tags(source: str, medium: str, campaign: str, content: str) -> dict[str, str]:
    return {"utm_source": source, "utm_medium": medium, "utm_campaign": campaign, "utm_content": content}


@given("the AI's record on Comet Courier is 1:00.00")
def ai_record() -> None:
    ai_won(3600)


@when(parsers.parse("a player shares a won run of {frames:d} frames on Comet Courier"), target_fixture="shared")
def share_won(frames: int) -> httpx.Response:
    return client.post(f"{SHARE_PATH}/runs", json=won_run(frames))


@when(parsers.parse("a player shares a run of {frames:d} frames that the replay does not win"), target_fixture="shared")
def share_lost(frames: int) -> httpx.Response:
    lost = {"version": "1.0.0", "frames": frames, "inputs": base64.b64encode(bytes(frames)).decode()}
    return client.post(f"{SHARE_PATH}/runs", json=lost)


@when("someone opens a share link whose run was changed by hand", target_fixture="page")
def open_forged() -> httpx.Response:
    url = client.post(f"{SHARE_PATH}/runs", json=won_run(3462)).json()["url"]
    signed, signature = url.rsplit(".", 1)
    return client.get(urlsplit(f"{signed}.{signature[::-1]}").path)


@when("someone opens the shared AI record of Comet Courier", target_fixture="page")
def open_record() -> httpx.Response:
    return client.get(f"{SHARE_PATH}/record")


@then(parsers.parse('the share text reads "{text}"'))
def share_text(shared: httpx.Response, text: str) -> None:
    assert shared.status_code == 200, shared.text
    assert shared.json()["text"] == text


@then(parsers.parse('the shared page is titled "{text}" and shows its 1200 by 630 card'), target_fixture="page")
def shared_page(shared: httpx.Response, text: str) -> httpx.Response:
    url = shared.json()["url"]
    page = client.get(urlsplit(url).path)
    assert page.status_code == 200, page.text
    assert meta(page.text, "og:title") == text
    assert meta(page.text, "og:url") == url
    assert meta(page.text, "og:image") == f"{url}/card.png"
    assert card_size(f"{urlsplit(url).path}/card.png") == (1200, 630)
    return page


@then(
    parsers.parse(
        "the shared page forwards to the game tagged with utm_source={source}, utm_medium={medium}, "
        "utm_campaign={campaign} and utm_content={content}"
    )
)
def forwards_to_game(page: httpx.Response, source: str, medium: str, campaign: str, content: str) -> None:
    assert forwarded(page) == (f"{GAME_URL}/", tags(source, medium, campaign, content))


@then(
    parsers.parse(
        "it forwards to the boards tagged with utm_source={source}, utm_medium={medium}, "
        "utm_campaign={campaign} and utm_content={content}"
    )
)
def forwards_to_boards(page: httpx.Response, source: str, medium: str, campaign: str, content: str) -> None:
    assert forwarded(page) == (BOARDS_URL, tags(source, medium, campaign, content))


@then("the share is refused as unprocessable")
def refused(shared: httpx.Response) -> None:
    assert shared.status_code == 422


@then("the page is not found")
def not_found(page: httpx.Response) -> None:
    assert page.status_code == 404
