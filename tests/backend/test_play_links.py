import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.backend.engagement.promotion import draft_dimensions
from retrospeedlab.backend.engagement.settings import ENGAGEMENT
from retrospeedlab.backend.narration.events import WON as WON_KIND
from retrospeedlab.backend.promotion.copy import PostCopy
from retrospeedlab.backend.promotion.desk import PromotionDesk
from retrospeedlab.backend.promotion.dimensions import CTA, ENDING, ENDINGS, HOOK, SHORT_CHOICES, choices
from retrospeedlab.backend.promotion.drafts import PromotionDraft
from retrospeedlab.backend.promotion.event import RECORD, Footage, PromotionEvent
from retrospeedlab.backend.promotion.scout import PromotionScout
from retrospeedlab.backend.promotion.settings import BLUESKY, YOUTUBE
from retrospeedlab.backend.promotion.short.timeline import END_CARD, Cut, marks
from tests.backend.moments import IDLE, moment
from tests.backend.test_promotion import POST, SETTINGS, SHORT

scenarios("features/play_links.feature")

LEVELS = ["Pine Depot", "Storm Spire"]
BEFORE = {"Pine Depot": 60.0, "Storm Spire": 104.917}
FOOTAGE = Footage(Path("run.mp4"), 99.75, 70.0, True, "Pip Express", 5.17)
CUT = Cut(start=71.75, end=99.75, level_start=70.0, final=True)
UNIT = "record:comet_courier:2:99.750"
NOW = datetime(2026, 12, 23, 18, tzinfo=UTC)


def scout() -> PromotionScout:
    return PromotionScout(PromotionDesk(SETTINGS, Path("media"), ENGAGEMENT), Path("games"))


def drafted(kind: str) -> PromotionEvent:
    found = scout()
    before = replace(
        moment(2, 30.0, None, IDLE),
        slug="comet_courier",
        game="Pip Express",
        version="2.1.0",
        levels=LEVELS,
        finished_levels=len(LEVELS),
        level_seconds=BEFORE,
    )
    faster = replace(before, level_seconds=BEFORE | {"Storm Spire": 99.75})
    if kind == "lab":
        asyncio.run(found.lab_progressed("comet_courier", "Pip Express", "20261223T1000", 4.0, 2.5))
    else:
        asyncio.run(found.observe(before, faster, WON_KIND if kind == "won" else None))
    event = found.desk.queue.get_nowait()
    assert event.kind == kind
    return event


@when(parsers.parse("the scout drafts the {kind} of Pip Express"), target_fixture="event")
def scouted(kind: str) -> PromotionEvent:
    return drafted(kind)


@given("the scout drafted the record of Pip Express", target_fixture="event")
def scouted_record() -> PromotionEvent:
    return drafted(RECORD)


@then(parsers.parse("the draft links to {link}"))
def links_to(event: PromotionEvent, link: str) -> None:
    assert event.link == link


@when("the writer asks for its Bluesky post", target_fixture="prompts")
def asked(monkeypatch: pytest.MonkeyPatch, event: PromotionEvent) -> list[str]:
    writer = PromotionDesk(SETTINGS, Path("media"), ENGAGEMENT).writer
    prompts: list[str] = []

    async def written(_: str, prompt: str, __: type[PostCopy]) -> PostCopy:
        prompts.append(prompt)
        return PostCopy(bluesky="1:39.75 on Storm Spire.")

    monkeypatch.setattr(writer, "written", written)
    asyncio.run(writer.post(event, POST))
    return prompts


@then(parsers.parse("the prompt names the link {link}"))
def names_link(prompts: list[str], link: str) -> None:
    assert link in prompts[0]


@when(parsers.parse("a Short with the {ending} ending is laid out"), target_fixture="shown")
def laid_out(ending: str) -> list[tuple[float, float, str, str]]:
    return [(cue.start, cue.end, cue.text, cue.style) for cue in marks(FOOTAGE, CUT, ENDINGS[ending])]


@then(parsers.parse('the hold after the finish shows "{card}" over games.retrospeedlab.com'))
def ends_on_card(shown: list[tuple[float, float, str, str]], card: str) -> None:
    assert (CUT.finish_at, CUT.total, f"{card}\\Ngames.retrospeedlab.com", END_CARD) in shown


@then("no caption names www.retrospeedlab.com")
def no_www(shown: list[tuple[float, float, str, str]]) -> None:
    assert not [text for _, _, text, _ in shown if "www." in text]


@when("the desk draws the dimensions of a Short and of a post", target_fixture="drawn")
def drawn_dimensions() -> tuple[dict[str, str], dict[str, str]]:
    short = draft_dimensions(ENGAGEMENT, YOUTUBE, RECORD, SHORT_CHOICES, UNIT, NOW)
    post = draft_dimensions(ENGAGEMENT, BLUESKY, RECORD, choices(True), UNIT, NOW)
    return short, post


@then("the Short's ending is beat or race and the post's call to action is watch, race, beat or none")
def drawn_calls(drawn: tuple[dict[str, str], dict[str, str]]) -> None:
    short, post = drawn
    assert set(ENDINGS) == {"beat", "race"} and short[ENDING] in ENDINGS
    assert set(choices(True)[CTA]) == {"watch", "race", "beat", "none"} and post[CTA] in choices(True)[CTA]


@then("a Short with the question hook and the race ending links with question-race as content")
def short_content() -> None:
    draft = PromotionDraft(
        event=UNIT,
        kind=RECORD,
        channel=YOUTUBE,
        variant=0,
        variants=[{**SHORT.variants[0].model_dump(), "dimensions": {HOOK: "question", ENDING: "race"}}],
        link="https://games.retrospeedlab.com/comet_courier/",
    )
    link = urlsplit(draft.published_link)
    assert link.path == "/comet_courier/" and parse_qs(link.query)["utm_content"] == ["question-race"]
