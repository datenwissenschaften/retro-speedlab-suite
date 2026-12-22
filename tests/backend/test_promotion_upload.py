import asyncio
import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.autonomy.critic import PNG, Image, Item, Verdict
from retrospeedlab.backend.autonomy.switch import SWITCH_ID, AutonomySwitch
from retrospeedlab.backend.database import as_utc, engine, utc_now
from retrospeedlab.backend.engagement.settings import ENGAGEMENT
from retrospeedlab.backend.promotion.desk import PromotionDesk
from retrospeedlab.backend.promotion.drafts import APPROVED, FAILED, PUBLISHED, REJECTED, PromotionDraft
from retrospeedlab.backend.promotion.event import RECORD, PromotionEvent
from retrospeedlab.backend.promotion.networks.youtube import TOKEN_URL, UPLOAD_URL
from retrospeedlab.backend.promotion.publisher import Publisher
from retrospeedlab.backend.promotion.quota import DAILY_UPLOADS, YoutubeUpload, next_quota_day
from retrospeedlab.backend.promotion.schedule import PromotionSchedule, publish_due
from retrospeedlab.backend.promotion.settings import YOUTUBE
from retrospeedlab.backend.promotion.short.render import Rendered
from retrospeedlab.backend.promotion.shorts import Short
from retrospeedlab.backend.promotion.slot import suggest_slot
from retrospeedlab.backend.promotion.upload import Uploader
from tests.backend.conftest import TEST_DIRECTORY
from tests.backend.test_promotion import SETTINGS, SHORT

VIDEO = "dQw4w9WgXcQ"
SESSION_URL = f"{UPLOAD_URL}?uploadType=resumable&upload_id=session"
EVENT = PromotionEvent("record:comet_courier:5:22.480", RECORD, "comet_courier", [], "https://site/progress", None)


@pytest.fixture(autouse=True)
def no_drafts() -> None:
    with Session(engine) as session:
        for table in (YoutubeUpload, PromotionSchedule, PromotionDraft):
            session.execute(delete(table))
        session.commit()


def short_file() -> Path:
    media = TEST_DIRECTORY / "short.mp4"
    media.write_bytes(b"mp4-bytes")
    return media


def youtube_draft(status: str) -> int:
    with Session(engine) as session:
        draft = PromotionDraft(
            event=f"record:{status}:{time.monotonic_ns()}",
            kind=RECORD,
            game="comet_courier",
            channel=YOUTUBE,
            variant=0,
            variants=[{"title": "8.6 s gone", "hook": "The AI cut 8.6 s", "description": "The AI cut Stage 5."}],
            facts=[],
            link="https://site/progress",
            media=str(short_file()),
            status=status,
        )
        session.add(draft)
        session.commit()
        return draft.id


def stored(draft_id: int) -> PromotionDraft:
    with Session(engine) as session:
        return session.get_one(PromotionDraft, draft_id)


def publish_time(draft_id: int) -> datetime:
    with Session(engine) as session:
        return as_utc(session.get_one(PromotionSchedule, draft_id).publish_at)


def reviewed(monkeypatch: pytest.MonkeyPatch, verdict: Verdict) -> PromotionDraft:
    items: list[Item] = []

    async def review(item: Item) -> Verdict:
        items.append(item)
        return verdict

    desk = PromotionDesk(SETTINGS, "games.example.com", TEST_DIRECTORY, ENGAGEMENT)
    monkeypatch.setattr(desk.critic, "review", review)
    still = TEST_DIRECTORY / "still.png"
    still.write_bytes(b"png-bytes")
    asyncio.run(desk.draft(EVENT, YOUTUBE, None, Short(SHORT, 0, Rendered(short_file(), still), {"hook": "challenge"})))
    [item] = items
    assert item.images == [Image(PNG, b"png-bytes")]
    assert SHORT.variants[0].title in item.text and SHORT.description in item.text
    with Session(engine) as session:
        return session.query(PromotionDraft).one()


def approved(draft: int) -> None:
    with Session(engine) as session:
        suggest_slot(session, session.get_one(PromotionDraft, draft), utc_now())


def youtube_answers(*upload_answers: httpx.Response) -> respx.Route:
    respx.post(TOKEN_URL).respond(json={"access_token": "fresh"})
    respx.put(SESSION_URL).respond(json={"id": VIDEO})
    return respx.post(UPLOAD_URL).mock(side_effect=list(upload_answers))


def started() -> httpx.Response:
    return httpx.Response(200, headers={"Location": SESSION_URL})


def refused(status: int, reason: str) -> httpx.Response:
    return httpx.Response(status, json={"error": {"code": status, "errors": [{"reason": reason}]}})


def uploaded(now: datetime) -> None:
    asyncio.run(Uploader(SETTINGS).upload_approved(now))


def test_a_short_that_passes_the_critic_is_approved_and_scheduled_without_the_owner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    draft = reviewed(monkeypatch, Verdict(passed=True, reason="On brand and true to the facts."))

    assert (draft.status, draft.message, draft.error, draft.decided is not None) == (APPROVED, None, None, True)
    assert publish_time(draft.id) > utc_now() and draft.copy["dimensions"] == {"hook": "challenge"}


@respx.mock
def test_a_short_the_critic_holds_is_rejected_with_the_reason_and_never_uploads(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    draft = reviewed(monkeypatch, Verdict(passed=False, reason="The still shows a famous plumber."))

    uploaded(utc_now())

    assert draft.status == REJECTED and draft.error == "Held by the critic: The still shows a famous plumber."
    assert not respx.calls
    with Session(engine) as session:
        assert session.get(PromotionSchedule, draft.id) is None


@respx.mock
def test_an_approved_short_uploads_resumably_at_its_slot() -> None:
    draft = youtube_draft(APPROVED)
    approved(draft)
    slot = publish_time(draft)
    initiated = youtube_answers(started())

    uploaded(utc_now())

    request = initiated.calls.last.request
    assert request.url.params["uploadType"] == "resumable" and request.url.params["part"] == "snippet,status"
    assert request.headers["authorization"] == "Bearer fresh"
    assert request.headers["x-upload-content-length"] == str(len(b"mp4-bytes"))
    metadata = json.loads(request.content)
    assert metadata["snippet"]["title"] == "8.6 s gone #Shorts"
    assert metadata["snippet"]["description"] == (
        f"The AI cut Stage 5.\n\n{stored(draft).published_link}\n\n#Shorts #speedrun #gamedev #retrogaming"
    )
    assert "speedrun" in metadata["snippet"]["tags"] and metadata["snippet"]["categoryId"] == "20"
    assert metadata["status"] == {
        "privacyStatus": "private",
        "publishAt": slot.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "selfDeclaredMadeForKids": False,
    }
    assert respx.calls.last.request.content == b"mp4-bytes"
    published = stored(draft)
    assert (published.status, published.post_id, as_utc(published.published or utc_now())) == (PUBLISHED, VIDEO, slot)


@respx.mock
def test_the_pause_holds_an_approved_short_back() -> None:
    draft = youtube_draft(APPROVED)
    approved(draft)
    with Session(engine) as session:
        session.get_one(AutonomySwitch, SWITCH_ID).paused = True
        session.commit()

    uploaded(utc_now())

    assert not respx.calls and stored(draft).status == APPROVED


@respx.mock
def test_the_daily_cap_holds_an_approved_short_back() -> None:
    earlier = [youtube_draft(PUBLISHED) for _ in range(DAILY_UPLOADS)]
    with Session(engine) as session:
        session.add_all(YoutubeUpload(draft_id=draft) for draft in earlier)
        session.commit()
    draft = youtube_draft(APPROVED)
    approved(draft)

    uploaded(utc_now())

    assert not respx.calls
    assert stored(draft).status == APPROVED


# the owner's guardrail (2026-12-22): at most three public posts a day per channel
@respx.mock
def test_a_fourth_short_in_a_quota_day_waits() -> None:
    earlier = [youtube_draft(PUBLISHED) for _ in range(3)]
    with Session(engine) as session:
        session.add_all(YoutubeUpload(draft_id=draft) for draft in earlier)
        session.commit()
    draft = youtube_draft(APPROVED)
    approved(draft)

    uploaded(utc_now())

    assert not respx.calls
    assert stored(draft).status == APPROVED


@respx.mock
def test_a_spent_quota_keeps_the_draft_and_retries_the_next_day() -> None:
    draft = youtube_draft(APPROVED)
    approved(draft)
    now = utc_now()
    uploader = Uploader(SETTINGS)
    initiated = youtube_answers(refused(403, "quotaExceeded"), started())

    asyncio.run(uploader.upload_approved(now))
    asyncio.run(uploader.upload_approved(now + timedelta(minutes=1)))
    with Session(engine) as session:
        session.get_one(PromotionSchedule, draft).publish_at = now - timedelta(minutes=1)
        session.commit()
    asyncio.run(publish_due(Publisher(SETTINGS)))

    assert stored(draft).status == APPROVED and initiated.call_count == 1

    later = next_quota_day(now) + timedelta(minutes=1)
    asyncio.run(uploader.upload_approved(later))

    assert initiated.call_count == 2 and stored(draft).status == PUBLISHED
    assert json.loads(initiated.calls.last.request.content)["status"]["privacyStatus"] == "public"
    assert as_utc(stored(draft).published or now) == later


def test_the_quota_day_turns_at_midnight_pacific_time() -> None:
    assert next_quota_day(datetime(2026, 12, 2, 7, 59, tzinfo=UTC)) == datetime(2026, 12, 2, 8, 0, tzinfo=UTC)
    assert next_quota_day(datetime(2026, 12, 2, 8, 0, tzinfo=UTC)) == datetime(2026, 12, 3, 8, 0, tzinfo=UTC)


@respx.mock
def test_a_failed_upload_keeps_the_error_for_the_alerts() -> None:
    draft = youtube_draft(APPROVED)
    approved(draft)
    youtube_answers(refused(400, "invalidTitle"))

    uploaded(utc_now())

    failed = stored(draft)
    assert failed.status == FAILED and failed.error is not None and "400" in failed.error


def test_the_suggested_slot_is_a_free_future_hour_with_a_gap() -> None:
    drafts = [youtube_draft(APPROVED) for _ in range(3)]
    now = datetime(2026, 11, 26, 10, 30, tzinfo=UTC)
    with Session(engine) as session:
        slots = [suggest_slot(session, session.get_one(PromotionDraft, draft), now).at for draft in drafts]
    assert slots == [
        now.replace(hour=16, minute=0),
        now.replace(hour=19, minute=0),
        now.replace(day=27, hour=16, minute=0),
    ]
