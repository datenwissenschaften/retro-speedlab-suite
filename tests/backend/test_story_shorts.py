import asyncio
from pathlib import Path

import pytest
from pytest_bdd import given, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine, utc_now
from retrospeedlab.backend.promotion import desk as desking
from retrospeedlab.backend.promotion import spotlight as spotlighting
from retrospeedlab.backend.promotion.copy import ShortCopy
from retrospeedlab.backend.promotion.dimensions import ENDINGS
from retrospeedlab.backend.promotion.drafts import APPROVED, PromotionDraft, PromotionRedraft
from retrospeedlab.backend.promotion.event import STORY, Footage, PromotionEvent
from retrospeedlab.backend.promotion.schedule import PromotionSchedule
from retrospeedlab.backend.promotion.settings import BLUESKY, YOUTUBE
from retrospeedlab.backend.promotion.short.render import Rendered, render_story
from retrospeedlab.backend.promotion.short.timeline import HOLD_SECONDS
from retrospeedlab.backend.promotion.shorts import Short
from retrospeedlab.backend.promotion.story import story_copy_of, story_short
from tests.backend.conftest import TEST_DIRECTORY
from tests.backend.test_owed_shorts import desk, draft_of
from tests.backend.test_promotion_render import SOURCE_SECONDS, level_video, probed

scenarios("features/story_shorts.feature")

GAMES = TEST_DIRECTORY / "story" / "games"
SLUG = "comet_courier"
HOOK = "Pip has five minutes to keep a promise to Mrs Odd. Think you can beat her there?"


@pytest.fixture(autouse=True)
def no_drafts() -> None:
    with Session(engine) as session:
        for table in (PromotionSchedule, PromotionRedraft, PromotionDraft, spotlighting.SpotlitLevel):
            session.execute(delete(table))
        session.commit()
    for video in GAMES.glob("*/*/story.mp4"):
        video.unlink()


@pytest.fixture
def handed() -> list[PromotionEvent]:
    return []


def page(slug: str) -> str:
    return f"https://site/{slug}/"


@given("Pip Express's intro is rendered")
def intro_rendered() -> None:
    video = GAMES / SLUG / "3" / "story.mp4"
    video.parent.mkdir(parents=True, exist_ok=True)
    video.write_bytes(b"mp4")


@when("the catch-up looks for a story twice")
def looked_twice(handed: list[PromotionEvent]) -> None:
    for _ in range(2):
        event = story_short(GAMES, page, utc_now())
        if event is not None:
            handed.append(event)


@when("the catch-up hands the story to the desk", target_fixture="event")
def handed_to_desk(monkeypatch: pytest.MonkeyPatch) -> PromotionEvent:
    event = story_short(GAMES, page, utc_now())
    assert event is not None

    async def made(_: PromotionEvent, footage: Footage, copy: ShortCopy, __: Path, ending: dict[str, str]) -> Short:
        still = TEST_DIRECTORY / "story-still.png"
        still.write_bytes(b"png-bytes")
        return Short(copy, 0, Rendered(footage.video, still), ending)

    promotion = desk(monkeypatch, set())
    monkeypatch.setattr(desking, "make_story_short", made)
    asyncio.run(promotion.promote(event))
    return event


@then("Pip Express's intro is handed to the desk once, with its hero, story and hook")
def handed_once(handed: list[PromotionEvent]) -> None:
    [event] = handed
    assert (event.key, event.kind, event.link) == (f"{STORY}:{SLUG}:3", STORY, page(SLUG))
    assert event.footage is not None and event.footage.video == GAMES / SLUG / "3" / "story.mp4"
    assert f"Narrator line: {HOOK}" in event.facts
    assert any(fact.startswith("Hero: Pip, who lives in room 1") for fact in event.facts)


@then("no story is handed to the desk")
def none_handed(handed: list[PromotionEvent]) -> None:
    assert handed == []


@then("the story has an approved YouTube draft with the hook as one of its titles")
def youtube_story(event: PromotionEvent) -> None:
    draft = draft_of(event, YOUTUBE)
    assert draft is not None and draft.status == APPROVED
    assert HOOK in [variant["title"] for variant in draft.variants]
    assert draft.copy["description"].startswith("Pip took Room 1")


@then("the story has a Bluesky post")
def bluesky_story(event: PromotionEvent) -> None:
    draft = draft_of(event, BLUESKY)
    assert draft is not None and draft.status == APPROVED


@then("both drafts are tagged as a story")
def tagged(event: PromotionEvent) -> None:
    for channel in (YOUTUBE, BLUESKY):
        draft = draft_of(event, channel)
        assert draft is not None and draft.kind == STORY
        assert "utm_campaign=story" in draft.published_link


@when("a story Short is rendered from an intro clip", target_fixture="rendered")
def rendered_story(tmp_path: Path) -> Rendered:
    copy = story_copy_of(SLUG)
    source = level_video(tmp_path / "story.mp4", [440, 880])
    return render_story(source, "Pip Express", copy.variants[0], ENDINGS["race"], tmp_path / "short")


@then("the story Short is 1080 by 1920 with sound and lasts the clip plus its end card")
def vertical(rendered: Rendered) -> None:
    probe = probed(rendered.video)
    video = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    assert (video["width"], video["height"]) == (1080, 1920)
    assert any(stream["codec_type"] == "audio" for stream in probe["streams"])
    assert float(probe["format"]["duration"]) == pytest.approx(SOURCE_SECONDS + HOLD_SECONDS, abs=0.1)
    assert rendered.still.is_file()
