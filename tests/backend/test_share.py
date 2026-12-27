import io
from collections.abc import Iterator
from datetime import UTC, datetime
from html import unescape

import httpx
import pytest
import respx
from PIL import Image
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import Session

from retrospeedlab.backend import database
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.engagement.shipped import ExperimentWinner
from retrospeedlab.backend.highscores.model import Highscore
from retrospeedlab.backend.share import router as share
from retrospeedlab.backend.share.facts import record_verdict, run_key, versus_ai

from .test_highscores import GAME_URL, WINNING_FRAME, ai_won, client, published_games

SHARE = "https://api.retrospeedlab.com/share/comet_courier"


def cover_png() -> bytes:
    picture = io.BytesIO()
    Image.new("RGB", (256, 240), "#e6b85c").save(picture, format="PNG")
    return picture.getvalue()


@pytest.fixture(autouse=True)
def covers() -> Iterator[respx.MockRouter]:
    share.covers.clear()
    share.cards.clear()
    with published_games() as mock:
        mock.get(f"{GAME_URL}/cover.png").mock(return_value=httpx.Response(200, content=cover_png()))
        yield mock


def saved(name: str, frames: int, version: str) -> str:
    with Session(engine) as session:
        highscore = Highscore(
            game="comet_courier",
            version=version,
            discord_id=name,
            name=name,
            frames=frames,
            inputs=bytes(frames - 1) + WINNING_FRAME,
            set_at=datetime.now(UTC),
        )
        session.add(highscore)
        session.commit()
        return run_key(highscore)


def meta(html: str, name: str) -> str:
    start = html.index(f'="{name}" content="') + len(name) + len('="" content="')
    return unescape(html[start : html.index('"', start)])


def card_size(path: str) -> tuple[int, int]:
    card = client.get(path)
    assert card.status_code == 200, card.text
    assert card.headers["content-type"] == "image/png"
    return Image.open(io.BytesIO(card.content)).size


def test_the_ai_record_is_shared_as_a_page_whose_meta_tags_name_its_card() -> None:
    ai_won(3600)
    saved("Speedy", 3300, "1.0.0")
    saved("Early", 3000, "0.9.0")

    page = client.get("/share/comet_courier/record")

    assert page.status_code == 200
    assert meta(page.text, "og:title") == "The AI's record on Comet Courier: 1:00.00"
    assert meta(page.text, "og:description").startswith("1 human beat the AI. Fastest human 0:55.00.")
    assert meta(page.text, "og:image") == f"{SHARE}/record/card.png"
    assert meta(page.text, "twitter:card") == "summary_large_image"
    assert meta(page.text, "refresh") == (
        "0; url=https://www.retrospeedlab.com/boards?utm_source=share&utm_campaign=record&utm_content=comet_courier"
    )
    assert card_size("/share/comet_courier/record/card.png") == (1200, 630)


def test_a_saved_highscore_is_shared_by_its_run_and_compared_with_the_ai() -> None:
    ai_won(3600)
    run = saved("<b>Speedy</b>", 3000, "1.0.0")

    page = client.get(f"/share/comet_courier/highscores/{run}")

    assert "<b>" not in page.text
    assert meta(page.text, "og:title") == "<b>Speedy</b> won Comet Courier in 0:50.00"
    assert meta(page.text, "og:description").startswith("Beat the AI by 10.00 s. AI record 1:00.00.")
    assert meta(page.text, "og:image") == f"{SHARE}/highscores/{run}/card.png"
    assert meta(page.text, "refresh") == (
        f"0; url={GAME_URL}/?vs={run}&utm_source=share&utm_campaign=highscore&utm_content=comet_courier%3A{run}"
    )
    assert card_size(f"/share/comet_courier/highscores/{run}/card.png") == (1200, 630)


def test_a_highscore_shared_in_the_share_text_test_dares_the_friend_and_tags_their_visit() -> None:
    ai_won(3600)
    run = saved("Speedy", 3000, "1.0.0")

    page = client.get(f"/share/comet_courier/highscores/{run}?share_text=dare")

    assert meta(page.text, "og:title") == "Can you beat Speedy's 0:50.00 on Comet Courier?"
    assert meta(page.text, "og:image") == f"{SHARE}/highscores/{run}/card.png"
    assert meta(page.text, "refresh") == (
        f"0; url={GAME_URL}/?vs={run}&share_text=dare"
        f"&utm_source=share&utm_campaign=highscore&utm_content=comet_courier%3A{run}"
    )
    assert client.get(f"/share/comet_courier/highscores/{run}?share_text=unknown").status_code == 422


def test_a_shipped_share_text_names_every_shared_highscore_without_tagging_the_visit() -> None:
    ai_won(3600)
    run = saved("Speedy", 3000, "1.0.0")
    with Session(engine) as session:
        session.add(ExperimentWinner(experiment="share_text", winner="dare"))
        session.commit()
    try:
        page = client.get(f"/share/comet_courier/highscores/{run}")
    finally:
        with Session(engine) as session:
            session.execute(delete(ExperimentWinner))
            session.commit()

    assert meta(page.text, "og:title") == "Can you beat Speedy's 0:50.00 on Comet Courier?"
    assert "share_text" not in meta(page.text, "refresh")


@pytest.mark.parametrize("human", [False, True])
def test_tech_stack_can_query_while_a_share_card_fetches_its_cover(
    human: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    ai_won(3600)
    run = saved("Speedy", 3000, "1.0.0")
    shared = f"highscores/{run}" if human else "record"
    single_connection = create_engine(engine.url, pool_size=1, max_overflow=0, pool_timeout=0)
    monkeypatch.setattr(database, "engine", single_connection)

    async def fetch_cover(slug: str) -> bytes:
        assert slug == "comet_courier"
        response = client.get("/tech-stack")
        assert response.status_code == 200
        assert response.json()["module"] == "retro-speedlab-suite"
        return cover_png()

    monkeypatch.setattr(share, "cover", fetch_cover)
    try:
        assert card_size(f"/share/comet_courier/{shared}/card.png") == (1200, 630)
    finally:
        single_connection.dispose()


def test_a_run_key_that_names_no_saved_run_shares_nothing() -> None:
    run = saved("Speedy", 3000, "1.0.0")
    guessed = f"{run.split('-')[0]}-{'0' * 16}"

    assert client.get(f"/share/comet_courier/highscores/{guessed}").status_code == 404
    assert client.get("/share/comet_courier/highscores/1").status_code == 404
    assert client.get(f"/share/blinkwisp/highscores/{run}").status_code == 404
    assert client.get("/share/comet_courier/record").status_code == 404


def test_a_highscore_of_an_earlier_version_is_not_compared_with_the_current_ai() -> None:
    ai_won(3600)
    run = saved("Early", 3000, "0.9.0")

    page = client.get(f"/share/comet_courier/highscores/{run}")

    assert meta(page.text, "og:description").startswith("Set on V0.9.0. The board is now on V1.0.")
    record = client.get("/share/comet_courier/record").text
    assert meta(record, "og:description").startswith("No human has beaten it yet. Be the first human to beat it. Every")


def test_the_verdicts_tell_who_is_ahead_and_by_how_much() -> None:
    assert record_verdict(3600, []) == "No human has beaten it yet"
    assert record_verdict(3600, [3600]) == "Tied with the fastest human"
    assert record_verdict(3600, [3900]) == "Leads humans by 5.00 s"
    assert record_verdict(3600, [3000, 3500, 4000]) == "2 humans beat the AI"
    assert versus_ai(3000, 3192) == "Beat the AI by 3.20 s"
    assert versus_ai(3192, 3000) == "3.20 s behind the AI"
    assert versus_ai(3000, 3000) == "Tied with the AI"
