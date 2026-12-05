import asyncio
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
import respx
from pytest_bdd import given, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.promotion.dimensions import CTA, HOOK, LENGTH, LINK, MEDIA, TAGS
from retrospeedlab.backend.promotion.drafts import APPROVED, PromotionDraft
from retrospeedlab.backend.promotion.event import WON
from retrospeedlab.backend.promotion.networks import bluesky
from retrospeedlab.backend.promotion.networks.posted import Posted
from retrospeedlab.backend.promotion.publisher import Publisher
from retrospeedlab.backend.promotion.settings import BLUESKY, YOUTUBE
from retrospeedlab.backend.promotion.upload import short_video
from retrospeedlab.backend.recap import poster
from retrospeedlab.backend.recap.learner import BULLETS, PLAIN, Variant
from retrospeedlab.backend.recap.model import RecapPost
from retrospeedlab.backend.recap.poster import post_recap
from retrospeedlab.backend.recap.sections import PROGRESS_PAGE as RECAP_PAGE
from retrospeedlab.utm import utm_link
from tests.backend.test_discord import SETTINGS as DISCORD
from tests.backend.test_promotion import SETTINGS
from tests.backend.test_recap_poster import AT, CHANNEL, HISTORY, LEVEL, MESSAGE, embed, live_store

scenarios("features/utm_links.feature")

PROGRESS_PAGE = "https://www.retrospeedlab.com/progress?game=comet_courier"
EVENT = "won:comet_courier"
COPY: dict[str, dict[str, Any]] = {
    BLUESKY: {
        "text": "Pip Express is beaten.",
        "dimensions": {HOOK: "number", LENGTH: "short", MEDIA: LINK, TAGS: "wide", CTA: "watch"},
    },
    YOUTUBE: {"title": "Beaten", "hook": "The AI won", "description": "The AI beat Pip Express."},
}


def tags(link: str) -> dict[str, list[str]]:
    return parse_qs(urlsplit(link).query)


def utm_tags(link: str) -> dict[str, list[str]]:
    return {name: values for name, values in tags(link).items() if name.startswith("utm_")}


@given("an approved Bluesky draft of Pip Express's win whose stored link has no tags", target_fixture="draft_id")
def bluesky_draft() -> int:
    return untagged_draft(BLUESKY)


@given("an approved YouTube draft of Pip Express's win whose stored link has no tags", target_fixture="draft_id")
def youtube_draft() -> int:
    return untagged_draft(YOUTUBE)


def untagged_draft(channel: str) -> int:
    with Session(engine) as session:
        session.execute(delete(PromotionDraft).where(PromotionDraft.event == EVENT))
        draft = PromotionDraft(
            event=EVENT,
            kind=WON,
            game="comet_courier",
            channel=channel,
            variant=0,
            variants=[COPY[channel]],
            facts=[],
            link=PROGRESS_PAGE,
            media=None,
            status=APPROVED,
        )
        session.add(draft)
        session.commit()
        return draft.id


@when("the publisher posts it", target_fixture="link")
def posted_link(monkeypatch: pytest.MonkeyPatch, draft_id: int) -> str:
    links: list[str] = []

    def published(_: dict[str, str], text: str, tags: tuple[str, ...], link: str, shown: object) -> Posted:
        links.append(link)
        return Posted("at://post/1", "https://bsky.app/profile/retrospeedlab/post/1")

    monkeypatch.setattr(bluesky, "publish", published)
    asyncio.run(Publisher(SETTINGS).publish(draft_id))
    [link] = links
    return link


@when("its Short's description is written", target_fixture="link")
def description_link(draft_id: int) -> str:
    with Session(engine) as session:
        description = short_video(session.get_one(PromotionDraft, draft_id), None).description
    [link] = [line for line in description.splitlines() if line.startswith(PROGRESS_PAGE.split("?")[0])]
    return link


@then("the posted link carries bluesky as source, won as campaign and the event as content")
def bluesky_tagged(link: str) -> None:
    assert utm_tags(link) == {"utm_source": [BLUESKY], "utm_campaign": [WON], "utm_content": [EVENT]}


@then("the posted link still names the game on the progress page")
def keeps_game(link: str) -> None:
    assert tags(link)["game"] == ["comet_courier"]


@then("the description's link carries youtube as source, won as campaign and the event as content")
def youtube_tagged(link: str) -> None:
    assert utm_tags(link) == {"utm_source": [YOUTUBE], "utm_campaign": [WON], "utm_content": [EVENT]}


@when("a link is tagged without a campaign", target_fixture="refusal")
def untagged() -> ValueError:
    with pytest.raises(ValueError) as refused:
        utm_link(PROGRESS_PAGE, BLUESKY, "", EVENT)
    return refused.value


@then("the link is refused for missing utm_campaign")
def refused(refusal: ValueError) -> None:
    assert "utm_campaign" in str(refusal)


@given("a day on which Pixel Pilgrim beat level 2 and its run got faster", target_fixture="store")
def recap_day(tmp_path: Path) -> object:
    with Session(engine) as session:
        session.execute(delete(RecapPost))
        session.commit()
    return live_store(tmp_path, [LEVEL], HISTORY)


@when("the daily recap goes out as plain bullets", target_fixture="recap")
def recap_links(monkeypatch: pytest.MonkeyPatch, store: Any) -> dict[str, str]:
    said: list[str] = []

    async def say(line: str) -> None:
        said.append(line)

    monkeypatch.setattr(poster, "say", say)
    monkeypatch.setattr(poster, "summaries", lambda _: [])
    monkeypatch.setattr(poster, "chosen_variant", lambda _, kinds, __: Variant(tuple(kinds), BULLETS, PLAIN))
    with respx.mock:
        posted = respx.post(CHANNEL).mock(return_value=httpx.Response(200, json={"id": MESSAGE}))
        asyncio.run(post_recap(store, DISCORD, None, AT))
    [line] = said
    return {"discord": embed(posted)["url"], "twitch": line.rsplit("More: ", 1)[1]}


RECAP_VARIANT = "bullets-plain-level-run"


@then("the recap's Discord link carries discord as source, recap as campaign and the variant as content")
def discord_recap_tagged(recap: dict[str, str]) -> None:
    assert recap["discord"].startswith(f"{RECAP_PAGE}?")
    assert utm_tags(recap["discord"]) == {
        "utm_source": ["discord"],
        "utm_campaign": ["recap"],
        "utm_content": [RECAP_VARIANT],
    }


@then("the recap's chat line links with twitch as source, recap as campaign and the variant as content")
def twitch_recap_tagged(recap: dict[str, str]) -> None:
    assert recap["twitch"].startswith(f"{RECAP_PAGE}?")
    assert utm_tags(recap["twitch"]) == {
        "utm_source": ["twitch"],
        "utm_campaign": ["recap"],
        "utm_content": [RECAP_VARIANT],
    }
