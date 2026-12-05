import asyncio
import io
import random
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from PIL import Image
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.promotion.dimensions import IMAGE, MEDIA, TAGS
from retrospeedlab.backend.promotion.drafts import APPROVED, FAILED, PromotionDraft
from retrospeedlab.backend.promotion.event import LAB, RECORD
from retrospeedlab.backend.promotion.networks.bluesky import BLOB_LIMIT, within_blob_limit
from retrospeedlab.backend.promotion.picture import SITE_IMAGE, Picture, picture
from retrospeedlab.backend.promotion.publisher import Publisher
from retrospeedlab.backend.promotion.settings import BLUESKY
from retrospeedlab.backend.share import router as share

from .test_highscores import GAME_URL, ai_ran, client, published_games
from .test_promotion import SETTINGS
from .test_share import cover_png

GAME_PAGE = "https://www.retrospeedlab.com/games/comet_courier"
SITE_PICTURE = b"site picture"
NO_RUN = "The share card of comet_courier cannot be made: the AI has no run on V1.0.0"


@pytest.fixture(autouse=True)
def network() -> Iterator[None]:
    share.covers.clear()
    share.cards.clear()
    with Session(engine) as session:
        session.execute(delete(PromotionDraft))
        session.commit()
    with published_games() as mock:
        mock.get(f"{GAME_URL}/cover.png").mock(return_value=httpx.Response(200, content=cover_png()))
        mock.get(SITE_IMAGE).mock(return_value=httpx.Response(200, content=SITE_PICTURE))
        yield


def draft(kind: str, media: str | None) -> PromotionDraft:
    return PromotionDraft(
        event=f"{kind}:comet_courier:1",
        kind=kind,
        game="comet_courier",
        channel=BLUESKY,
        variant=0,
        variants=[{"text": "Stage 5 in 22.48 s.", "dimensions": {MEDIA: IMAGE, TAGS: "core"}}],
        facts=[],
        link=GAME_PAGE,
        media=media,
        status=APPROVED,
    )


def chosen(kind: str, media: str | None) -> Picture:
    with Session(engine) as session:
        return asyncio.run(picture(session, draft(kind, media)))


def noise_png(width: int, height: int) -> bytes:
    noise = Image.frombytes("RGB", (width, height), random.Random(width).randbytes(width * height * 3))
    png = io.BytesIO()
    noise.save(png, format="PNG")
    return png.getvalue()


def test_a_short_still_is_the_picture_and_the_link_stays(tmp_path: Path) -> None:
    still = tmp_path / "still.png"
    still.write_bytes(b"still")

    assert chosen(RECORD, str(still)) == Picture(draft(RECORD, None).published_link, "still.png", b"still")


def test_a_record_without_a_still_shows_the_share_card_and_links_its_page() -> None:
    ai_ran(3600, False)

    shown = chosen(RECORD, None)

    assert shown.link == "https://api.retrospeedlab.com/share/comet_courier/record"
    assert shown.image == client.get("/share/comet_courier/record/card.png").content
    assert Image.open(io.BytesIO(shown.image)).size == (1200, 630)
    assert "The AI&#x27;s run on Comet Courier: 1 of 2 levels cleared" in client.get("/share/comet_courier/record").text


def test_kinds_without_a_share_page_keep_their_link_and_show_the_site_picture() -> None:
    assert chosen(LAB, None) == Picture(draft(LAB, None).published_link, "og-image.jpg", SITE_PICTURE)


def test_a_record_whose_card_cannot_be_made_fails_its_publish_loudly(monkeypatch: pytest.MonkeyPatch) -> None:
    with Session(engine) as session:
        record = draft(RECORD, None)
        session.add(record)
        session.commit()
        record_id = record.id

    asyncio.run(Publisher(SETTINGS).publish(record_id))

    with Session(engine) as session:
        failed = session.get_one(PromotionDraft, record_id)
        assert failed.status == FAILED and NO_RUN in str(failed.error)


def test_a_picture_under_the_blob_limit_is_sent_unchanged() -> None:
    small = cover_png()

    assert within_blob_limit(small) == small


def test_a_picture_over_the_blob_limit_is_sent_as_a_smaller_jpeg() -> None:
    noisy = noise_png(800, 600)

    fitted = within_blob_limit(noisy)

    assert len(noisy) > BLOB_LIMIT >= len(fitted)
    assert Image.open(io.BytesIO(fitted)).format == "JPEG"


def test_a_picture_too_big_even_as_jpeg_is_refused() -> None:
    with pytest.raises(ValueError, match="over Bluesky's 1000000 byte limit"):
        within_blob_limit(noise_png(3000, 2000))
