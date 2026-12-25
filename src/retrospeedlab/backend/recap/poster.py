import asyncio
from datetime import datetime, timedelta

import httpx
from loguru import logger
from sqlalchemy.orm import Session

from retrospeedlab.utm import utm_link

from ..database import as_utc, engine, utc_now
from ..discord.post import UTM_SOURCE, Announcement, message, post_message
from ..discord.settings import DiscordSettings
from ..discord.writer import written
from ..engagement.assignment import period_of
from ..engagement.next_variant import next_variant
from ..engagement.settings import ENGAGEMENT
from ..lab_runs.router import summaries
from ..lakehouse.lake import LakeUnavailable
from ..live.speedrun import Speedrun
from ..live.store import SNAPSHOT, LiveStore
from ..streamelements.chat import say
from .learner import CHANCE, SEPARATOR, Variant, chosen_hour, chosen_variant, followed
from .model import RecapPost, last_post, scored
from .sections import Day, Section, best_human, chat_line, day_sections, facts_of, human_bests, nothing_new
from .text import SYSTEM, prompt, recap_check, template, title

DAY = timedelta(days=1)
MIN_GAP = timedelta(hours=12)
REPORT_WAIT_SECONDS = 60
SPEEDRUN = "speedrun"
MILESTONES = "milestones"
EXPECTED = (httpx.HTTPError, KeyError, ValueError, LookupError, LakeUnavailable)
TWITCH, RECAP = "twitch", "recap"


def next_recap(now: datetime, last: datetime | None, hour: int) -> datetime:
    earliest = now if last is None else max(now, as_utc(last) + MIN_GAP)
    at = earliest.replace(hour=hour, minute=0, second=0, microsecond=0)
    return at if at > earliest else at + DAY


def reported(store: LiveStore) -> bool:
    return SNAPSHOT in store.documents and SPEEDRUN in store.metadata()


async def reported_run(store: LiveStore) -> dict:
    while not reported(store):
        await asyncio.sleep(REPORT_WAIT_SECONDS)
    return store.metadata()[SPEEDRUN]


def today(metadata: dict, at: datetime) -> Day:
    run, since = Speedrun.model_validate(metadata), at - DAY
    with Session(engine) as session:
        lab, humans, best = summaries(session), human_bests(session, since), best_human(session, run.game)
    return Day(run, metadata[MILESTONES], lab, humans, best, since)


def shown(sections: list[Section], variant: Variant) -> list[Section]:
    by_kind = {section.kind: section for section in sections}
    return [by_kind[kind] for kind in variant.sections]


def published_link(lead: list[Section], variant: Variant, source: str) -> str:
    return utm_link(lead[0].link, source, RECAP, SEPARATOR.join((variant.form, variant.emoji, *variant.sections)))


def planned(sections: list[Section], at: datetime) -> Variant | None:
    with Session(engine) as session:
        last = last_post(session)
        if nothing_new(sections, None if last is None else last.facts):
            return None
        kinds = [section.kind for section in sections]
        scored_variant = followed(next_variant(ENGAGEMENT, RECAP, period_of(at)).content, kinds)
        return scored_variant or chosen_variant(scored(session), kinds, CHANCE)


async def sent(
    discord: DiscordSettings, openrouter: dict[str, str] | None, lead: list[Section], variant: Variant
) -> tuple[str, str]:
    check = recap_check(facts_of(lead), variant)
    text = await written(openrouter, SYSTEM, prompt(lead, variant), check, template(lead, variant))
    link = published_link(lead, variant, UTM_SOURCE)
    recap = Announcement(discord.announcements_channel, None, title(variant), text, link)
    return await post_message(discord.token, discord.announcements_channel, message(recap), None), text


async def post_recap(
    store: LiveStore, discord: DiscordSettings | None, openrouter: dict[str, str] | None, at: datetime
) -> None:
    sections = day_sections(today(await reported_run(store), at))
    variant = await asyncio.to_thread(planned, sections, at)
    if variant is None:
        logger.info("Daily recap skipped: nothing new since the last one")
        return
    lead = shown(sections, variant)
    line = chat_line(lead, published_link(lead, variant, TWITCH))
    await say(line)
    if discord is None:
        return
    message_id, text = await sent(discord, openrouter, lead, variant)
    with Session(engine) as session:
        session.add(
            RecapPost(
                channel=discord.announcements_channel,
                message=message_id,
                posted=utc_now(),
                hour=at.hour,
                sections=list(variant.sections),
                form=variant.form,
                emoji=variant.emoji,
                facts=facts_of(sections),
                text=text,
            )
        )
        session.commit()
    logger.info(f"Daily recap: {line}")


async def recap_daily(store: LiveStore, discord: DiscordSettings | None, openrouter: dict[str, str] | None) -> None:
    while True:
        with Session(engine) as session:
            last = last_post(session)
            at = next_recap(utc_now(), None if last is None else last.posted, chosen_hour(scored(session), CHANCE))
        await asyncio.sleep((at - utc_now()).total_seconds())
        try:
            await post_recap(store, discord, openrouter, at)
        except EXPECTED as error:
            logger.error(f"The daily recap failed: {error!r}")
