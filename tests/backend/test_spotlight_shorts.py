import asyncio
from datetime import timedelta
from pathlib import Path

import pytest
from pytest_bdd import given, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine, utc_now
from retrospeedlab.backend.engagement.settings import ENGAGEMENT
from retrospeedlab.backend.live.speedrun import Speedrun
from retrospeedlab.backend.promotion import spotlight as spotlighting
from retrospeedlab.backend.promotion.drafts import APPROVED, PUBLISHED, PromotionDraft, PromotionRedraft
from retrospeedlab.backend.promotion.event import PromotionEvent
from retrospeedlab.backend.promotion.schedule import PromotionSchedule
from retrospeedlab.backend.promotion.settings import BLUESKY, YOUTUBE
from tests.backend.conftest import TEST_DIRECTORY
from tests.backend.moments import IDLE, speedrun_metadata
from tests.backend.test_owed_shorts import desk, draft_of

scenarios("features/spotlight_shorts.feature")

GAMES = TEST_DIRECTORY / "spotlight" / "games"
SLUG = "comet_courier"
LEVEL_VIDEO = GAMES / SLUG / "1" / "levels" / "1.mp4"
LEVEL_KEY = f"{SLUG}:1:62.000"


@pytest.fixture(autouse=True)
def no_drafts() -> None:
    with Session(engine) as session:
        for table in (PromotionSchedule, PromotionRedraft, PromotionDraft, spotlighting.SpotlitLevel):
            session.execute(delete(table))
        session.commit()


@pytest.fixture
def handed() -> list[PromotionEvent]:
    return []


def page(slug: str) -> str:
    return f"https://site/progress?game={slug}"


def youtube_draft(event: str, status: str, age: timedelta) -> None:
    with Session(engine) as session:
        session.add(
            PromotionDraft(
                event=event,
                kind="record",
                game=SLUG,
                channel=YOUTUBE,
                variant=0,
                variants=[],
                facts=[],
                link=page(SLUG),
                media=None,
                status=status,
                created=utc_now() - age,
            )
        )
        session.commit()


def looked_up(monkeypatch: pytest.MonkeyPatch, runs: dict[str, Speedrun]) -> PromotionEvent | None:
    monkeypatch.setattr(spotlighting, "shows_record", lambda footage: footage.video == LEVEL_VIDEO)
    return spotlighting.spotlight_short(runs, GAMES, page, ENGAGEMENT, utc_now())


@given("Pip Express's verified run, whose level video shows its Level 1 record", target_fixture="runs")
def verified_run() -> dict[str, Speedrun]:
    LEVEL_VIDEO.parent.mkdir(parents=True, exist_ok=True)
    LEVEL_VIDEO.write_bytes(b"mp4")
    run = speedrun_metadata(2, 120.0, None, IDLE)["speedrun"]
    run["game"] |= {"id": SLUG, "slug": SLUG, "title": "Pip Express"}
    return {SLUG: Speedrun.model_validate(run)}


@given("the Level 1 record had its YouTube Short 3 days ago")
def record_had_short() -> None:
    youtube_draft(f"record:{LEVEL_KEY}", PUBLISHED, timedelta(days=3))


@given("another record got its YouTube draft an hour ago")
def drafted_today() -> None:
    youtube_draft("record:other:2:30.000", APPROVED, timedelta(hours=1))


@when("the catch-up looks for a spotlight twice")
def looked_twice(monkeypatch: pytest.MonkeyPatch, runs: dict[str, Speedrun], handed: list[PromotionEvent]) -> None:
    for _ in range(2):
        event = looked_up(monkeypatch, runs)
        if event is not None:
            handed.append(event)


@when("the catch-up hands the spotlight to the desk", target_fixture="event")
def handed_to_desk(monkeypatch: pytest.MonkeyPatch, runs: dict[str, Speedrun]) -> PromotionEvent:
    event = looked_up(monkeypatch, runs)
    assert event is not None
    shown: set[Path] = {LEVEL_VIDEO}
    asyncio.run(desk(monkeypatch, shown).promote(event))
    return event


@then("Level 1 of Pip Express is handed to the desk once, with its time and its level video")
def handed_once(handed: list[PromotionEvent]) -> None:
    [event] = handed
    assert event.key == f"spotlight:{LEVEL_KEY}"
    assert event.footage is not None and event.footage.video == LEVEL_VIDEO and event.footage.seconds == 62.0
    assert "Level: Level 1" in event.facts and event.link == page(SLUG)
    assert any(fact.endswith("so far: 1:02.00") for fact in event.facts)


@then("no spotlight is handed to the desk")
def none_handed(handed: list[PromotionEvent]) -> None:
    assert handed == []


@then("the spotlight has an approved YouTube draft and no Bluesky post")
def youtube_only(event: PromotionEvent) -> None:
    draft = draft_of(event, YOUTUBE)
    assert draft is not None and draft.status == APPROVED
    assert draft_of(event, BLUESKY) is None
