import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import delete
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.orm import Session

from retrospeedlab.backend.autonomy.switch import SWITCH_ID, AutonomySwitch
from retrospeedlab.backend.database import as_utc, engine, utc_now
from retrospeedlab.backend.promotion import hours
from retrospeedlab.backend.promotion import publisher as publishing
from retrospeedlab.backend.promotion import schedule as scheduling
from retrospeedlab.backend.promotion.dimensions import CTA, HOOK, LENGTH, LINK, MEDIA, TAG_SETS, TAGS, VIDEO
from retrospeedlab.backend.promotion.drafts import APPROVED, FAILED, PUBLISHED, PromotionDraft
from retrospeedlab.backend.promotion.event import RECORD
from retrospeedlab.backend.promotion.metrics import PromotionMetric
from retrospeedlab.backend.promotion.networks import bluesky
from retrospeedlab.backend.promotion.networks.posted import Posted
from retrospeedlab.backend.promotion.publisher import Publisher
from retrospeedlab.backend.promotion.schedule import PromotionSchedule, publish_due, publish_regularly, schedule
from retrospeedlab.backend.promotion.settings import BLUESKY, YOUTUBE, PromotionSettings
from tests.backend.test_promotion import SETTINGS

NOW = datetime(2026, 11, 19, 10, 0, tzinfo=UTC)
EVENING = datetime(2026, 11, 19, 19, 0, tzinfo=UTC)
DAY = timedelta(days=1)


@pytest.fixture(autouse=True)
def no_serendipity(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hours, "SERENDIPITY", 0)


@pytest.fixture(autouse=True)
def nothing_stored() -> None:
    with Session(engine) as session:
        for table in (PromotionSchedule, PromotionMetric, PromotionDraft):
            session.execute(delete(table))
        session.commit()


def stored(channel: str, status: str, published: datetime | None) -> int:
    with Session(engine) as session:
        draft = PromotionDraft(
            event=f"{RECORD}:{channel}:{status}:{published}:{utc_now().timestamp()}",
            kind=RECORD,
            game="comet_courier",
            channel=channel,
            variant=0,
            variants=[{"text": "Stage 5 in 22.48 s."}],
            facts=[],
            link="https://site/progress",
            media=None,
            status=status,
            published=published,
        )
        session.add(draft)
        session.commit()
        return draft.id


def measured(channel: str, published: datetime, likes: int) -> None:
    draft = stored(channel, PUBLISHED, published)
    with Session(engine) as session:
        for after, seen in ((timedelta(hours=6), 0), (DAY, likes), (2 * DAY, likes * 10)):
            session.add(
                PromotionMetric(
                    draft_id=draft,
                    channel=channel,
                    variant=0,
                    views=None,
                    likes=seen,
                    reposts=1,
                    replies=None,
                    average_view_seconds=None,
                    subscribers_gained=None,
                    copy={},
                    measured=published + after,
                )
            )
        session.commit()


def scheduled(draft: int, now: datetime) -> datetime:
    with Session(engine) as session:
        return schedule(session, draft, now).at


def test_the_most_engaging_measured_hour_is_chosen() -> None:
    measured(BLUESKY, EVENING - 5 * DAY, 9)
    measured(BLUESKY, EVENING.replace(hour=8) - 4 * DAY, 2)
    measured(BLUESKY, EVENING.replace(hour=8) - 3 * DAY, 3)
    with Session(engine) as session:
        slot = schedule(session, stored(BLUESKY, APPROVED, None), NOW)
    assert slot.at == EVENING
    assert slot.told == "goes out Thu 21:00 SAST, the most engaging hour of 3 measured bluesky posts"


def test_serendipity_tries_a_less_tried_hour(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hours, "SERENDIPITY", 1)
    measured(BLUESKY, EVENING - 5 * DAY, 9)
    with Session(engine) as session:
        slot = schedule(session, stored(BLUESKY, APPROVED, None), NOW)
    assert slot.at.hour != EVENING.hour
    assert "a less tried hour, for serendipity, after 1 measured bluesky posts" in slot.told


def test_the_daily_cap_queues_to_the_next_allowed_slot() -> None:
    measured(BLUESKY, EVENING - 5 * DAY, 9)
    approved = [stored(BLUESKY, APPROVED, None) for _ in range(3)]
    assert [scheduled(draft, NOW) for draft in approved] == [EVENING, EVENING, EVENING + DAY]
    stored(YOUTUBE, PUBLISHED, NOW - timedelta(hours=2))
    stored(YOUTUBE, PUBLISHED, NOW - timedelta(hours=1))
    assert scheduled(stored(YOUTUBE, APPROVED, None), NOW) == NOW - timedelta(hours=2) + DAY


def test_due_drafts_publish_after_a_restart_and_later_ones_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    sends: list[int] = []

    async def sent(_: PromotionSettings, __: Session, draft: PromotionDraft) -> Posted:
        sends.append(draft.id)
        return Posted(f"at://post/{draft.id}", f"https://bsky.app/profile/retrospeedlab/post/{draft.id}")

    monkeypatch.setattr(publishing, "sent", sent)
    due, later, unscheduled = (stored(BLUESKY, APPROVED, None) for _ in range(3))
    scheduled(due, utc_now() - timedelta(minutes=5))
    scheduled(later, utc_now() + 3 * DAY)

    asyncio.run(publish_due(Publisher(SETTINGS)))

    assert sends == [due, unscheduled]
    with Session(engine) as session:
        assert session.get_one(PromotionDraft, later).status == APPROVED
        assert as_utc(session.get_one(PromotionSchedule, later).publish_at) > utc_now()


def test_the_bluesky_switch_and_the_pause_hold_due_posts(monkeypatch: pytest.MonkeyPatch) -> None:
    sends: list[int] = []

    async def sent(_: PromotionSettings, __: Session, draft: PromotionDraft) -> Posted:
        sends.append(draft.id)
        return Posted(f"at://post/{draft.id}", f"https://bsky.app/profile/retrospeedlab/post/{draft.id}")

    monkeypatch.setattr(publishing, "sent", sent)
    held = stored(BLUESKY, APPROVED, None)
    scheduled(held, utc_now() - timedelta(minutes=5))

    asyncio.run(publish_due(Publisher(replace(SETTINGS, bluesky_autopublish=False))))
    assert sends == []
    with Session(engine) as session:
        session.get_one(AutonomySwitch, SWITCH_ID).paused = True
        session.commit()
    asyncio.run(publish_due(Publisher(SETTINGS)))
    assert sends == []
    with Session(engine) as session:
        session.get_one(AutonomySwitch, SWITCH_ID).paused = False
        session.commit()
    asyncio.run(publish_due(Publisher(SETTINGS)))
    assert sends == [held]


def bluesky_post(media: str, video: str | None) -> int:
    dimensions = {HOOK: "number", LENGTH: "short", MEDIA: media, TAGS: "wide", CTA: "watch"}
    with Session(engine) as session:
        draft = PromotionDraft(
            event=f"{RECORD}:{media}:{utc_now().timestamp()}",
            kind=RECORD,
            game="comet_courier",
            channel=BLUESKY,
            variant=0,
            variants=[{"text": "22.48 s on Stage 5.", "dimensions": dimensions}],
            facts=[],
            link="https://www.retrospeedlab.com/progress",
            media=video,
            status=APPROVED,
        )
        session.add(draft)
        session.commit()
        return draft.id


def test_a_bluesky_post_goes_out_as_its_dimensions_say(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[tuple[str, tuple[str, ...], object]] = []
    video = tmp_path / "short.mp4"
    video.write_bytes(b"mp4")

    def published(_: dict[str, str], text: str, tags: tuple[str, ...], link: str, shown: object) -> Posted:
        calls.append((link, tags, shown))
        return Posted(f"at://post/{len(calls)}", f"https://bsky.app/profile/retrospeedlab/post/{len(calls)}")

    monkeypatch.setattr(bluesky, "publish", published)
    monkeypatch.setattr(bluesky, "publish_video", published)
    linked, filmed, missing, old = (
        bluesky_post(LINK, None),
        bluesky_post(VIDEO, str(video)),
        bluesky_post(VIDEO, None),
        stored(BLUESKY, APPROVED, None),
    )
    publisher = Publisher(SETTINGS)
    for draft in (linked, filmed, missing, old):
        asyncio.run(publisher.publish(draft))

    wide = TAG_SETS["wide"]
    with Session(engine) as session:
        assert calls == [
            (session.get_one(PromotionDraft, linked).published_link, wide, None),
            (session.get_one(PromotionDraft, filmed).published_link, wide, video),
        ]
        assert [session.get_one(PromotionDraft, draft).status for draft in (linked, filmed, missing, old)] == [
            PUBLISHED,
            PUBLISHED,
            FAILED,
            FAILED,
        ]
        assert "predates" in str(session.get_one(PromotionDraft, old).error)


class Stopped(Exception):
    pass


def test_a_database_pool_timeout_waits_for_the_next_check(monkeypatch: pytest.MonkeyPatch) -> None:
    checks: list[int] = []

    async def publish_due(_: Publisher) -> None:
        checks.append(len(checks))
        if len(checks) == 1:
            raise PoolTimeout("QueuePool limit of size 10 overflow 20 reached")
        raise Stopped

    monkeypatch.setattr(scheduling, "publish_due", publish_due)
    monkeypatch.setattr(scheduling, "PUBLISH_CHECK_SECONDS", 0)

    with pytest.raises(Stopped):
        asyncio.run(publish_regularly(Publisher(SETTINGS)))

    assert checks == [0, 1]
