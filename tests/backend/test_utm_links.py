import asyncio
import html
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.addresses import GAMES_URL
from retrospeedlab.arcade import itch
from retrospeedlab.arcade.site import site_games
from retrospeedlab.backend.articles.blog import blog_markdown
from retrospeedlab.backend.articles.devto import article_body
from retrospeedlab.backend.articles.linkedin import post_body
from retrospeedlab.backend.articles.model import Article
from retrospeedlab.backend.badges.earners import Earner
from retrospeedlab.backend.badges.herald import badge_post
from retrospeedlab.backend.chat_commands import router as chat
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.records import RecordHerald
from retrospeedlab.backend.highscores.model import Board
from retrospeedlab.backend.main import app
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
from retrospeedlab.backend.releases.herald import ReleaseHerald
from retrospeedlab.backend.seasons.herald import challenge_post, shout_out
from retrospeedlab.backend.seasons.model import Challenge, Winner
from retrospeedlab.backend.tech_stack.model import CollectionGame
from retrospeedlab.backend.twitch.panels import DESCRIPTION_LIMIT, PANELS, TITLE_LIMIT, Panel, panel_text
from retrospeedlab.utm import OWN_LINK, utm_link
from tests.backend.moments import IDLE, moment
from tests.backend.test_articles import DRAFT, SLUG
from tests.backend.test_discord import LEVEL as LEVEL_BEATEN
from tests.backend.test_discord import SETTINGS as DISCORD
from tests.backend.test_highscores import ai_won, published_games
from tests.backend.test_promotion import SETTINGS
from tests.backend.test_recap_poster import AT, CHANNEL, HISTORY, LEVEL, MESSAGE, embed, live_store
from tests.backend.test_share import meta, saved

scenarios("features/utm_links.feature")

PROGRESS_PAGE = "https://www.retrospeedlab.com/progress?game=comet_courier"
EVENT = "won:comet_courier"
REPOSITORY = "https://github.com/datenwissenschaften/retro-speedlab-suite"
COPY: dict[str, dict[str, Any]] = {
    BLUESKY: {
        "text": "Pip Express is beaten.",
        "dimensions": {HOOK: "number", LENGTH: "short", MEDIA: LINK, TAGS: "wide", CTA: "watch"},
    },
    YOUTUBE: {
        "title": "Beaten",
        "hook": "The AI won",
        "description": "The AI beat Pip Express.",
        "dimensions": {HOOK: "question"},
    },
}
OLD_SHORT = {key: value for key, value in COPY[YOUTUBE].items() if key != "dimensions"}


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


@given("an approved YouTube draft of Pip Express's win saved before the dimensions existed", target_fixture="draft_id")
def old_youtube_draft() -> int:
    return untagged_draft(YOUTUBE, OLD_SHORT)


def untagged_draft(channel: str, copy: dict[str, Any] | None = None) -> int:
    with Session(engine) as session:
        session.execute(delete(PromotionDraft).where(PromotionDraft.event == EVENT))
        draft = PromotionDraft(
            event=EVENT,
            kind=WON,
            game="comet_courier",
            channel=channel,
            variant=0,
            variants=[copy or COPY[channel]],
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


@then("the posted link carries bluesky as source, won as campaign and the post's dimensions as content")
def bluesky_tagged(link: str) -> None:
    variant = "number-short-link-wide-watch"
    assert utm_tags(link) == {"utm_source": [BLUESKY], "utm_campaign": [WON], "utm_content": [variant]}


@then("the posted link still names the game on the progress page")
def keeps_game(link: str) -> None:
    assert tags(link)["game"] == ["comet_courier"]


@then("the description's link carries youtube as source, won as campaign and the hook as content")
def youtube_hook_tagged(link: str) -> None:
    assert utm_tags(link) == {"utm_source": [YOUTUBE], "utm_campaign": [WON], "utm_content": ["question"]}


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


@given(
    "an article whose Markdown and LinkedIn text link to the progress page and the games site",
    target_fixture="article",
)
def linked_article() -> Article:
    links = f"See [the progress]({PROGRESS_PAGE}) and play at {GAMES_URL}. Code: {REPOSITORY}."
    return Article(**{**DRAFT, "slug": SLUG, "markdown": f"{DRAFT['markdown']}\n{links}\n", "linkedin": links})


@when("it is written for the blog, dev.to and LinkedIn", target_fixture="outlets")
def article_outlets(article: Article) -> dict[str, str]:
    return {
        "blog": blog_markdown(article, date(2026, 12, 5)),
        "devto": article_body(article)["article"]["body_markdown"],
        "linkedin": post_body(article, "urn:li:person:owner", "urn:li:image:cover")["commentary"].replace("\\", ""),
    }


@then("each outlet's links to RetroSpeedLab carry the outlet as source, article as campaign and the slug as content")
def article_links_tagged(outlets: dict[str, str]) -> None:
    for outlet, text in outlets.items():
        tagged = {"utm_source": [outlet], "utm_campaign": ["article"], "utm_content": [SLUG]}
        assert f"({utm_link(PROGRESS_PAGE, outlet, 'article', SLUG)})" in text
        assert f" {utm_link(GAMES_URL, outlet, 'article', SLUG)}. " in text
        assert utm_tags(utm_link(GAMES_URL, outlet, "article", SLUG)) == tagged


@then("its other links stay as they are")
def other_links_untagged(outlets: dict[str, str]) -> None:
    for text in outlets.values():
        assert f"Code: {REPOSITORY}." in text


PIP_EXPRESS = CollectionGame(
    number=1,
    slug="comet_courier",
    title="Pip Express",
    version="2.0.5",
    released=date(2026, 11, 14),
    genre="Momentum platformer",
    pitch="Pip runs parcels over the rooftops.",
)
WEEK = datetime(2026, 11, 30, tzinfo=UTC)
BOARD = Board(
    game="comet_courier",
    title="Pip Express",
    version="2.0.5",
    released=date(2026, 11, 14),
    frame_rate=60.0,
    humans=0,
    entries=[],
    ai_splits=[],
    plays=None,
    itch_plays=None,
)
WINNER = Winner(week="2026-W48", game="comet_courier", title="Pip Express", name="Sam", seconds=400.0, ai_seconds=None)


def herald_link(herald: str) -> str:
    news = respx.post(f"{DISCORD_API}/channels/news/messages").mock(return_value=httpx.Response(200))
    records = respx.post(f"{DISCORD_API}/channels/records/messages").mock(return_value=httpx.Response(200))
    if herald == "record":
        first = replace(moment(2, 30.0, None, IDLE), slug="comet_courier", milestones=[])
        record = RecordHerald(DISCORD, "https://www.retrospeedlab.com/progress")
        asyncio.run(record.observe(None, first, None))
        asyncio.run(record.observe(first, replace(first, milestones=[LEVEL_BEATEN]), None))
        return embed(records)["url"]
    if herald == "release":
        asyncio.run(ReleaseHerald(DISCORD, GAMES_URL).post(PIP_EXPRESS, ["Faster parcels."], False))
        return embed(news)["url"]
    if herald == "challenge":
        return challenge_post(
            DISCORD, Challenge(week="2026-W49", starts=WEEK, ends=WEEK, board=BOARD, previous=None)
        ).link
    if herald == "winner":
        return shout_out(DISCORD, WINNER).link
    return badge_post(DISCORD, Earner("7", "Sam", PIP_EXPRESS, 24000, 27000)).link


@when(parsers.parse("the {herald} herald announces Pip Express"), target_fixture="herald_post")
def herald_announces(herald: str) -> str:
    with respx.mock:
        return herald_link(herald)


@then(parsers.parse("its link carries discord as source, {campaign} as campaign and {event} as content"))
def herald_tagged(herald_post: str, campaign: str, event: str) -> None:
    assert utm_tags(herald_post) == {"utm_source": ["discord"], "utm_campaign": [campaign], "utm_content": [event]}


@when(parsers.parse("a viewer types !{command} about Pip Express"), target_fixture="chat_line")
def chat_command(command: str, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr(chat, "game_runs", dict)
    return TestClient(app).get(f"/chat/{command}", params={"game": "comet courier", "key": "chat-key"}).text


@then(parsers.parse("its link to {page} carries twitch as source, command as campaign and {command} as content"))
def chat_command_tagged(chat_line: str, page: str, command: str) -> None:
    link = chat_line.split()[-1]
    assert link.startswith(f"{page}?")
    assert utm_tags(link) == {"utm_source": ["twitch"], "utm_campaign": ["command"], "utm_content": [command]}


@given("the AI's record on Pip Express and a saved highscore on it", target_fixture="run")
def shared_runs() -> str:
    with published_games():
        ai_won(3600)
        return saved("Speedy", 3000, "1.0.0")


@when(parsers.parse("the {kind} of Pip Express is shared"), target_fixture="share_link")
def shared_page(kind: str, run: str) -> str:
    path = {"record": "record", "highscore": f"highscores/{run}"}[kind]
    return meta(TestClient(app).get(f"/share/comet_courier/{path}").text, "refresh").removeprefix("0; url=")


@then(
    parsers.parse(
        "the share page's link to {page} carries share as source, {kind} as campaign and the {key} as content"
    )
)
def share_link_tagged(share_link: str, run: str, page: str, kind: str, key: str) -> None:
    content = {"game": "comet_courier", "game and run": f"comet_courier:{run}"}[key]
    assert share_link.startswith(f"{page}?")
    assert utm_tags(share_link) == {"utm_source": ["share"], "utm_campaign": [kind], "utm_content": [content]}


@given("the docs site's navigation and pages", target_fixture="pages")
def pages() -> dict[str, str]:
    site = Path(__file__).resolve().parents[2] / "docs-site"
    pages = {
        page.relative_to(site / "pages").with_suffix("").as_posix(): page.read_text()
        for page in (site / "pages").rglob("*.md")
    }
    return {"nav": (site / "mkdocs.yml").read_text(), **pages}


@when(
    "their links to www.retrospeedlab.com and games.retrospeedlab.com are read",
    target_fixture="own_links",
)
def own_links(pages: dict[str, str]) -> list[tuple[str, str]]:
    return [(page, found[0]) for page, text in pages.items() for found in OWN_LINK.finditer(text)]


@then("each link carries docs as source, docs as campaign and its page as content")
def own_links_tagged(own_links: list[tuple[str, str]]) -> None:
    assert own_links
    for page, link in own_links:
        assert utm_tags(link) == {"utm_source": ["docs"], "utm_campaign": ["docs"], "utm_content": [page]}, link


@when("the Twitch panels' texts are written", target_fixture="written_panels")
def written_panels() -> list[Panel]:
    return PANELS


@then("each panel's link carries twitch as source, panel as campaign and the panel as content")
def panel_links_tagged(written_panels: list[Panel]) -> None:
    assert written_panels
    for panel in written_panels:
        assert utm_tags(panel.link) == {"utm_source": ["twitch"], "utm_campaign": ["panel"], "utm_content": [panel.key]}
        assert [found[0] for found in OWN_LINK.finditer(panel_text(panel))] == [panel.link]


@then("each panel fits Twitch's limits for a title and a description")
def panels_fit(written_panels: list[Panel]) -> None:
    for panel in written_panels:
        assert len(panel.title) <= TITLE_LIMIT
        assert len(panel_text(panel)) <= DESCRIPTION_LIMIT


@given("the itch.io pack's menu and the bar over each game", target_fixture="pages")
def pack_pages() -> dict[str, str]:
    games = site_games()
    return {"menu": html.unescape(itch.index(games)), **{game.slug: html.unescape(itch.bar(game)) for game in games}}


@then("each link carries itch as source, pack as campaign and its place as content")
def pack_links_tagged(own_links: list[tuple[str, str]]) -> None:
    slugs = [game.slug for game in site_games()]
    places = ["menu", *(f"menu:{slug}" for slug in slugs), *(f"bar:{slug}" for slug in slugs)]
    expected = [{"utm_source": ["itch"], "utm_campaign": ["pack"], "utm_content": [place]} for place in places]
    assert sorted((utm_tags(link) for _, link in own_links), key=str) == sorted(expected, key=str)
