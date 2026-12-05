import asyncio
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from pytest_bdd import given, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.autonomy.critic import Item, Verdict
from retrospeedlab.backend.database import engine, utc_now
from retrospeedlab.backend.engagement.settings import ENGAGEMENT
from retrospeedlab.backend.promotion import catch_up as catching_up
from retrospeedlab.backend.promotion import desk as desking
from retrospeedlab.backend.promotion.copy import PostCopy
from retrospeedlab.backend.promotion.drafts import (
    APPROVED,
    FAILED,
    REJECTED,
    WAITING,
    PromotionDraft,
    PromotionRedraft,
)
from retrospeedlab.backend.promotion.event import Footage, PromotionEvent
from retrospeedlab.backend.promotion.facts import moment_events
from retrospeedlab.backend.promotion.schedule import PromotionSchedule
from retrospeedlab.backend.promotion.settings import BLUESKY, YOUTUBE
from retrospeedlab.backend.promotion.short.render import Rendered
from retrospeedlab.backend.promotion.shorts import Short
from tests.backend.conftest import TEST_DIRECTORY
from tests.backend.moments import IDLE, moment
from tests.backend.test_promotion import SETTINGS, SHORT, made_parts

scenarios("features/owed_shorts.feature")

GAMES = TEST_DIRECTORY / "owed" / "games"
VERSIONS = {"comet_courier": "2.1.0"}
LEVELS = ["Pine Depot", "Noodle Row", "Gear Yard", "Fog Pier", "Storm Spire", "Comet Gate"]
BEFORE = {level: 60.0 for level in LEVELS} | {"Storm Spire": 104.917}
OLD = timedelta(days=4)


@pytest.fixture(autouse=True)
def no_drafts() -> None:
    with Session(engine) as session:
        for table in (PromotionSchedule, PromotionRedraft, PromotionDraft):
            session.execute(delete(table))
        session.commit()


@pytest.fixture
def shown() -> set[Path]:
    return set()


@pytest.fixture
def handed() -> list[PromotionEvent]:
    return []


def storm_spire_record() -> PromotionEvent:
    before = replace(
        moment(2, 30.0, None, IDLE),
        slug="comet_courier",
        game="Pip Express",
        version=VERSIONS["comet_courier"],
        levels=LEVELS,
        finished_levels=len(LEVELS),
        level_seconds=BEFORE,
    )
    faster = replace(before, level_seconds=BEFORE | {"Storm Spire": 99.75})
    [event] = moment_events(before, faster, None, GAMES, "https://site/progress?game=comet_courier")
    return event


def footage_of(event: PromotionEvent) -> Footage:
    if event.footage is None:
        raise AssertionError(f"{event.key} has no footage")
    return event.footage


def draft_of(event: PromotionEvent, channel: str) -> PromotionDraft | None:
    with Session(engine) as session:
        found = session.query(PromotionDraft).filter_by(event=event.key, channel=channel)
        return found.one_or_none()


def youtube_draft(event: PromotionEvent, status: str, age: timedelta) -> None:
    with Session(engine) as session:
        session.add(
            PromotionDraft(
                event=event.key,
                kind=event.kind,
                game=event.game,
                channel=YOUTUBE,
                variant=0,
                variants=[],
                facts=event.facts,
                link=event.link,
                media=None,
                status=status,
                created=utc_now() - age,
            )
        )
        session.commit()


def desk(monkeypatch: pytest.MonkeyPatch, shown: set[Path]) -> desking.PromotionDesk:
    async def recorded(footage: Footage) -> bool:
        return footage.video in shown

    async def post(_: PromotionEvent, __: dict[str, str]) -> PostCopy:
        return PostCopy(bluesky="Storm Spire fell to 1:39.75 in Pip Express.")

    async def short(*_: object) -> Short:
        still = TEST_DIRECTORY / "owed-still.png"
        still.write_bytes(b"png-bytes")
        return Short(SHORT, 0, Rendered(TEST_DIRECTORY / "owed-short.mp4", still), {"hook": "challenge"})

    async def review(_: Item) -> Verdict:
        return Verdict(passed=True, reason="True to the facts.")

    monkeypatch.setattr(desking, "recorded", recorded)
    monkeypatch.setattr(desking, "shows_record", lambda footage: footage.video in shown)
    monkeypatch.setattr(desking, "short_parts", made_parts)
    monkeypatch.setattr(desking, "has_effects", lambda _: True)
    monkeypatch.setattr(desking, "make_short", short)
    promotion = desking.PromotionDesk(SETTINGS, "games.example.com", TEST_DIRECTORY / "owed-media", ENGAGEMENT)
    monkeypatch.setattr(promotion.writer, "post", post)
    monkeypatch.setattr(promotion.critic, "review", review)
    return promotion


def looked_up(monkeypatch: pytest.MonkeyPatch, shown: set[Path]) -> PromotionEvent | None:
    monkeypatch.setattr(catching_up, "shows_record", lambda footage: footage.video in shown)
    return catching_up.owed_short(GAMES, VERSIONS, utc_now())


@given(
    "a level record of Pip Express whose level video does not show the record yet",
    target_fixture="event",
)
def late_record() -> PromotionEvent:
    return storm_spire_record()


@given("a YouTube draft waiting for the Short of a level record of Pip Express", target_fixture="event")
def waiting_record() -> PromotionEvent:
    event = storm_spire_record()
    youtube_draft(event, WAITING, timedelta(hours=1))
    return event


@given("a YouTube draft waiting for the Short of a level record of Pip Express since 4 days", target_fixture="event")
def old_waiting_record() -> PromotionEvent:
    event = storm_spire_record()
    youtube_draft(event, WAITING, OLD)
    return event


@given("a YouTube draft of a level record of Pip Express that the critic held", target_fixture="event")
def held_record() -> PromotionEvent:
    event = storm_spire_record()
    youtube_draft(event, REJECTED, timedelta(hours=1))
    return event


@given("the level video now shows the record")
def video_shows(event: PromotionEvent, shown: set[Path]) -> None:
    shown.add(footage_of(event).video)


@when("the desk promotes the record")
def promoted(monkeypatch: pytest.MonkeyPatch, event: PromotionEvent, shown: set[Path]) -> None:
    asyncio.run(desk(monkeypatch, shown).promote(event))


@when("the catch-up looks for owed Shorts twice")
def looked_twice(monkeypatch: pytest.MonkeyPatch, shown: set[Path], handed: list[PromotionEvent]) -> None:
    for _ in range(2):
        owed = looked_up(monkeypatch, shown)
        if owed is not None:
            handed.append(owed)


@when("the catch-up hands the record to the desk")
def handed_to_desk(monkeypatch: pytest.MonkeyPatch, shown: set[Path]) -> None:
    owed = looked_up(monkeypatch, shown)
    assert owed is not None
    asyncio.run(desk(monkeypatch, shown).promote(owed))


@then("the record has a YouTube draft waiting for its Short")
def owes_short(event: PromotionEvent) -> None:
    draft = draft_of(event, YOUTUBE)
    assert draft is not None and draft.status == WAITING


@then("the record has a Bluesky post")
def has_post(event: PromotionEvent) -> None:
    draft = draft_of(event, BLUESKY)
    assert draft is not None and draft.status == APPROVED


@then("the record is handed to the desk once")
def handed_once(event: PromotionEvent, handed: list[PromotionEvent]) -> None:
    assert [owed.key for owed in handed] == [event.key]
    assert handed[0].facts == event.facts and handed[0].link == event.link


@then("its footage is the level video of the record, with its title and the time it saved")
def same_footage(event: PromotionEvent, handed: list[PromotionEvent]) -> None:
    expected, footage = footage_of(event), footage_of(handed[0])
    assert replace(footage, saved=None) == replace(expected, saved=None)
    assert footage.saved is not None and expected.saved is not None
    assert f"{footage.saved:.2f}" == f"{expected.saved:.2f}"


@then("the record's one YouTube draft is approved with its Short")
def approved_short(event: PromotionEvent) -> None:
    with Session(engine) as session:
        [draft] = session.query(PromotionDraft).filter_by(event=event.key, channel=YOUTUBE).all()
        assert draft.status == APPROVED
        assert draft.media == str(TEST_DIRECTORY / "owed-short.mp4")
        assert draft.copy["title"] == SHORT.variants[0].title
        assert session.get(PromotionSchedule, draft.id) is not None


@then("no record is handed to the desk")
def none_handed(handed: list[PromotionEvent]) -> None:
    assert handed == []


@then("the draft failed because the level video never showed the record")
def gave_up(event: PromotionEvent) -> None:
    draft = draft_of(event, YOUTUBE)
    assert draft is not None and draft.status == FAILED
    assert draft.error == catching_up.NEVER_SHOWN
