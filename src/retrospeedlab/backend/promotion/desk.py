import asyncio
import subprocess
from pathlib import Path
from typing import Any

import anthropic
import httpx
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..autonomy.critic import PNG, Critic, Image, Item
from ..database import engine, utc_now
from ..engagement.promotion import draft_dimensions, draft_order
from ..engagement.settings import EngagementSettings
from ..lakehouse.outbox import publish
from ..narration.line import Refusal
from .dimensions import IMAGE, MEDIA, SHORT_CHOICES, STORY_CHOICES, VIDEO, choices
from .drafts import APPROVED, OWED, REJECTED, WAITING, PromotionDraft, PromotionRedraft, has_room
from .event import LAB, NEW_GAME, RECORD, SPOTLIGHT, STORY, WEEKLY, WON, PromotionEvent
from .payloads import DRAFTS_TOPIC, draft_payload
from .schedule import schedule
from .settings import BLUESKY, YOUTUBE, PromotionSettings
from .short.render import has_effects
from .shorts import Short, make_short, make_story_short, recorded, short_parts, shows_record
from .slot import suggest_slot
from .story import story_copy_of
from .usage import record_usage
from .writer import Writer

EXPECTED = (anthropic.APIError, httpx.HTTPError, ValueError, LookupError, OSError, subprocess.CalledProcessError)
SHORT_ITEM = "YouTube Short: its title, hook, description and a still of the video"
LATE = "Waits for the level video to show the record"
SOCIAL = (BLUESKY,)
NETWORKS = {
    RECORD: (YOUTUBE, *SOCIAL),
    WON: (YOUTUBE, *SOCIAL),
    SPOTLIGHT: (YOUTUBE,),
    STORY: (YOUTUBE, *SOCIAL),
    NEW_GAME: SOCIAL,
    LAB: SOCIAL,
    WEEKLY: SOCIAL,
}


def free(event: PromotionEvent, channels: list[str]) -> list[str]:
    with Session(engine) as session:
        redrafted = session.get(PromotionRedraft, event.key) is not None
        drafts = session.scalars(select(PromotionDraft).where(PromotionDraft.event == event.key))
        done = {draft.channel for draft in drafts if not (redrafted and draft.status in OWED)}
        return [
            channel
            for channel in NETWORKS[event.kind]
            if channel in channels and channel not in done and has_room(session, channel, event.kind, utc_now())
        ]


def stored(session: Session, event: PromotionEvent, channel: str) -> PromotionDraft:
    found = select(PromotionDraft).where(PromotionDraft.event == event.key, PromotionDraft.channel == channel)
    draft = session.scalars(found).one_or_none()
    if draft is None:
        draft = PromotionDraft(
            event=event.key, kind=event.kind, game=event.game, channel=channel, facts=event.facts, link=event.link
        )
        session.add(draft)
    return draft


async def late(event: PromotionEvent) -> bool:
    if event.kind != RECORD or event.footage is None:
        return False
    return not await asyncio.to_thread(shows_record, event.footage)


def owe_short(event: PromotionEvent) -> None:
    with Session(engine) as session:
        draft = stored(session, event, YOUTUBE)
        draft.variant, draft.variants, draft.media = 0, [], None
        draft.status, draft.error, draft.decided = WAITING, LATE, None
        session.commit()
        logger.info(f"Promotion: draft {draft.id} of {event.key} waits for the level video to show the record")


def bluesky_media(post: dict[str, Any], short: Short | None) -> Path | None:
    if short is None:
        return None
    shown = post["dimensions"][MEDIA]
    return short.rendered.video if shown == VIDEO else short.rendered.still if shown == IMAGE else None


def network_copy(
    channel: str, post: dict[str, Any] | None, short: Short | None
) -> tuple[list[dict[str, Any]], Path | None]:
    if channel == YOUTUBE and short is not None:
        variants = [
            {**variant.model_dump(), "description": short.copy.description, "dimensions": short.dimensions}
            for variant in short.copy.variants
        ]
        return variants, short.rendered.video
    if post is None:
        raise ValueError(f"No post was written for {channel}")
    return [post], bluesky_media(post, short)


def short_item(facts: list[str], copy: dict[str, Any], still: Path) -> Item:
    text = f"Title: {copy['title']}\nHook: {copy['hook']}\nDescription: {copy['description']}"
    return Item(SHORT_ITEM, "\n".join(facts), text, [Image(PNG, still.read_bytes())])


def reviewed(session: Session, draft: PromotionDraft) -> None:
    publish(session, DRAFTS_TOPIC, str(draft.id), draft_payload(draft))
    session.commit()
    if draft.status == REJECTED:
        logger.info(f"Promotion: draft {draft.id} of {draft.event} stays unpublished: {draft.error}")
        return
    slot = suggest_slot(session, draft, utc_now())
    logger.info(f"Promotion: draft {draft.id} of {draft.event} passed the critic and {slot.told}")


def queued(session: Session, draft: PromotionDraft) -> None:
    publish(session, DRAFTS_TOPIC, str(draft.id), draft_payload(draft))
    slot = schedule(session, draft.id, utc_now())
    logger.info(f"Promotion: draft {draft.id} of {draft.event} {slot.told}, {draft.copy['dimensions']}")


class PromotionDesk:
    def __init__(self, settings: PromotionSettings, media: Path, engagement: EngagementSettings) -> None:
        self.settings = settings
        self.engagement = engagement
        self.writer = Writer(settings.anthropic_key)
        self.critic = Critic(settings.anthropic_key)
        self.media = media
        self.queue: asyncio.Queue[PromotionEvent] = asyncio.Queue()

    def submit(self, event: PromotionEvent) -> None:
        logger.info(f"Promotion: {event.key} waits for its drafts")
        self.queue.put_nowait(event)

    async def run(self) -> None:
        while True:
            waiting = [await self.queue.get()]
            while not self.queue.empty():
                waiting.append(self.queue.get_nowait())
            event, *later = draft_order(self.engagement, waiting, utc_now())
            for queued in later:
                self.queue.put_nowait(queued)
            try:
                await self.promote(event)
            except EXPECTED as error:
                logger.error(f"Promotion: {event.key} was not drafted: {error!r}")

    async def promote(self, event: PromotionEvent) -> None:
        channels = free(event, self.settings.drafted)
        if not channels:
            logger.info(f"Promotion: {event.key} has no network with room today")
            return
        try:
            short = await self.short(event)
        finally:
            record_usage(event, [YOUTUBE] if YOUTUBE in channels else [], self.writer.drained())
        if short is None and YOUTUBE in channels:
            channels.remove(YOUTUBE)
            if await late(event):
                owe_short(event)
        social = [channel for channel in channels if channel in SOCIAL]
        try:
            post = await self.post(event, short) if social else None
        finally:
            record_usage(event, social, self.writer.drained())
        for channel in channels:
            await self.draft(event, channel, post, short)

    async def post(self, event: PromotionEvent, short: Short | None) -> dict[str, Any]:
        dimensions = draft_dimensions(
            self.engagement, BLUESKY, event.kind, choices(short is not None), event.key, utc_now()
        )
        written = await self.writer.post(event, dimensions)
        return {"text": written.bluesky, "dimensions": dimensions}

    async def short(self, event: PromotionEvent) -> Short | None:
        if event.kind == STORY:
            return await self.story_short(event)
        if event.footage is None or not await recorded(event.footage):
            return None
        directory = self.media / event.key.replace(":", "-")
        try:
            parts = short_parts(event.game)
            if parts.soundtrack is not None and not await asyncio.to_thread(has_effects, event.footage.video):
                raise Refusal(f"{event.footage.video.name} has no effects stream")
            dimensions = draft_dimensions(self.engagement, YOUTUBE, event.kind, SHORT_CHOICES, event.key, utc_now())
            return await make_short(self.writer, event, event.footage, parts, directory, dimensions)
        except Refusal as refusal:
            logger.warning(f"Promotion: {event.key} gets no Short: {refusal!r}")
            return None

    async def story_short(self, event: PromotionEvent) -> Short:
        if event.footage is None or event.game is None:
            raise ValueError(f"{event.key} names no game or intro clip for its Short")
        dimensions = draft_dimensions(self.engagement, YOUTUBE, event.kind, STORY_CHOICES, event.key, utc_now())
        directory = self.media / event.key.replace(":", "-")
        return await make_story_short(event, event.footage, story_copy_of(event.game), directory, dimensions)

    async def draft(
        self, event: PromotionEvent, channel: str, post: dict[str, Any] | None, short: Short | None
    ) -> None:
        variants, media = network_copy(channel, post, short)
        variant = short.variant if channel == YOUTUBE and short is not None else 0
        verdict = None
        if channel == YOUTUBE and short is not None:
            verdict = await self.critic.review(short_item(event.facts, variants[variant], short.rendered.still))
        with Session(engine) as session:
            draft = stored(session, event, channel)
            draft.variant, draft.variants, draft.media = variant, variants, None if media is None else str(media)
            draft.status = APPROVED if verdict is None or verdict.passed else REJECTED
            draft.error = None if verdict is None or verdict.passed else f"Held by the critic: {verdict.reason}"[:500]
            draft.decided = None if verdict is None else utc_now()
            session.commit()
            if channel == YOUTUBE:
                reviewed(session, draft)
                return
            queued(session, draft)
