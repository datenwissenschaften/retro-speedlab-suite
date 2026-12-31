import asyncio
import json
from base64 import b64decode, b64encode
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.articles.linkedin import TOKEN_URL, USERINFO_URL, little_text
from retrospeedlab.backend.articles.model import PUBLISHED, Article, LinkedInGrant
from retrospeedlab.backend.articles.publisher import publish_round
from retrospeedlab.backend.articles.router import articles_router
from retrospeedlab.backend.articles.settings import ArticleKeys
from retrospeedlab.backend.autonomy.critic import JPEG, Critic, Image, Item, Verdict
from retrospeedlab.backend.autonomy.switch import SWITCH_ID, AutonomySwitch
from retrospeedlab.backend.database import Base, engine, utc_now
from retrospeedlab.backend.highscores.settings import DiscordLogin
from retrospeedlab.backend.main import app
from retrospeedlab.backend.sso.gate import SESSION_COOKIE, SESSION_SALT, Gate
from retrospeedlab.backend.sso.settings import SsoSettings

UPLOAD = {"X-API-Key": "upload-key"}
SLUG = "small-files-slow-uplink"
KEYS = ArticleKeys("website-token", "linkedin-client", "linkedin-secret", "devto-key")
COVER = b64encode(b"\xff\xd8 cover").decode()
CHART = b64encode(b"<svg/>").decode()
BODY = "## Where the time went\n\n```python\n# a comment, not a heading\n```\n\n" + "The chain read small files. " * 30
DRAFT = {
    "title": "Small files, slow uplink: a lakehouse on two servers",
    "description": "How auto compaction cut the hourly Spark chain of a two-server Delta lakehouse to 13 minutes.",
    "tags": ["spark", "deltalake", "dataengineering"],
    "cover_alt": "Two server towers joined by glowing pipelines",
    "markdown": f"{BODY}\n\n![Hourly chain](/blog/{SLUG}/chain.svg)\n",
    "linkedin": "Small files cost more than big data (a #DataEngineering story): " + "numbers from a lake. " * 5,
    "files": {"cover.jpg": COVER, "chain.svg": CHART},
}
client = TestClient(app)
GRANT_DAYS = {"holds for nine days": 9, "expired a day ago": -1, "was never made": None}

SUITE = "https://api.github.com/repos/datenwissenschaften/retro-speedlab-suite"
SUITE_URL = "https://github.com/datenwissenschaften/retro-speedlab-suite"
SITEMAP = Path(__file__).parents[2] / "web/site/public/sitemap.xml"
BLOG_INDEX = "<loc>https://www.retrospeedlab.com/blog</loc>"
POST_ENTRY = f"    <url>\n        <loc>https://www.retrospeedlab.com/blog/{SLUG}</loc>\n    </url>\n"
BRANCH = f"blog/{SLUG}"
PULL = {"html_url": f"{SUITE_URL}/pull/7", "state": "open", "merged_at": None}
APPROVED_EARLIER = timedelta(hours=2)
RULE_REFUSAL = '{"message":"Repository rule violations found. Cannot create ref due to creations being restricted."}'
PULLS = {
    "is still open": PULL,
    "merged 31 minutes ago": {**PULL, "state": "closed", "merged_at": (utc_now() - timedelta(minutes=31)).isoformat()},
    "merged 90 minutes ago": {**PULL, "state": "closed", "merged_at": (utc_now() - timedelta(minutes=90)).isoformat()},
    "was closed without merging": {**PULL, "state": "closed"},
}
ERRORS = {
    "none": None,
    "the missed deploy": "the website still hasn't updated.",
    "the closed pull request": "the website change didn't go through.",
    "GitHub's refusal": "GitHub won't let me post it yet.",
}

scenarios("features/articles_without_linkedin.feature", "features/articles_on_the_suite_blog.feature")


def uploaded() -> None:
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(delete(Article))
        session.execute(delete(LinkedInGrant))
        session.commit()
    assert client.put(f"/articles/{SLUG}", json=DRAFT, headers=UPLOAD).status_code == 204


def critic(monkeypatch: pytest.MonkeyPatch, verdict: Verdict, items: list[Item]) -> Critic:
    judge = Critic("key")

    async def review(item: Item) -> Verdict:
        items.append(item)
        return verdict

    monkeypatch.setattr(judge, "review", review)
    return judge


def self_approved(monkeypatch: pytest.MonkeyPatch, keys: ArticleKeys | None) -> list[Item]:
    items: list[Item] = []
    passing = critic(monkeypatch, Verdict(passed=True, reason="On brand."), items)
    asyncio.run(publish_round(keys, passing, utc_now(), False))
    return items


def state() -> dict:
    return client.get(f"/articles/{SLUG}", headers=UPLOAD).json()


def switched(held: bool) -> None:
    with Session(engine) as session:
        session.get_one(AutonomySwitch, SWITCH_ID).paused = held
        session.commit()


def test_a_draft_needs_its_images_and_starts_its_headings_at_h2() -> None:
    uploaded()
    missing = {**DRAFT, "files": {"cover.jpg": COVER}}
    titled = {**DRAFT, "markdown": f"# Title\n\n{BODY}"}

    assert client.put(f"/articles/{SLUG}", json=missing, headers=UPLOAD).status_code == 422
    assert client.put(f"/articles/{SLUG}", json=titled, headers=UPLOAD).status_code == 422
    assert client.put(f"/articles/{SLUG}", json=DRAFT, headers={"X-API-Key": "wrong"}).status_code == 401


def test_a_draft_the_critic_passes_renders_the_exact_payloads_in_a_dry_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    uploaded()

    [item] = self_approved(monkeypatch, None)
    rendered = state()
    devto = rendered["payloads"]["devto"]["article"]
    website = rendered["payloads"]["website"]

    assert item.images == [Image(JPEG, b"\xff\xd8 cover")] and DRAFT["title"] in item.text
    assert rendered["status"] == "rendered"
    assert devto["canonical_url"] == f"https://www.retrospeedlab.com/blog/{SLUG}"
    chart = (
        f"https://www.retrospeedlab.com/blog/{SLUG}/chain.svg?utm_source=devto&utm_campaign=article&utm_content={SLUG}"
    )
    assert f"]({chart})" in devto["body_markdown"]
    assert website[f"src/content/blog/{SLUG}.md"].startswith("---\ntitle: 'Small files, slow uplink")
    assert set(website["files"]) == {
        f"src/content/blog/{SLUG}.md",
        f"public/blog/{SLUG}/cover.jpg",
        f"public/blog/{SLUG}/chain.svg",
    }
    commentary = rendered["payloads"]["linkedin"]["commentary"]
    assert commentary.endswith(f"\n\nhttps://www.datenwissenschaften.com/blog/{SLUG}")


def test_a_draft_the_critic_holds_is_dismissed_with_the_reason(monkeypatch: pytest.MonkeyPatch) -> None:
    uploaded()
    holding = critic(monkeypatch, Verdict(passed=False, reason="The cover shows a famous console."), [])

    asyncio.run(publish_round(None, holding, utc_now(), False))

    assert (state()["status"], state()["error"]) == (
        "dismissed",
        "Held by the critic: The cover shows a famous console.",
    )


def test_two_weekly_articles_and_two_launches_go_out_a_week_and_the_pause_holds_the_next(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    uploaded()
    with Session(engine) as session:
        for slug in ("monday", "thursday", "first-launch", "last-week"):
            session.add(Article(**{**DRAFT, "slug": slug, "status": "published", "approved": utc_now()}))
        session.commit()

    assert self_approved(monkeypatch, None) == []
    assert state()["status"] == "draft"
    with Session(engine) as session:
        session.get_one(Article, "last-week").approved = utc_now() - timedelta(days=8)
        session.commit()
    switched(True)
    assert self_approved(monkeypatch, None) == []
    switched(False)
    assert len(self_approved(monkeypatch, None)) == 1


def test_a_failed_article_retries_its_step_on_the_hourly_round(monkeypatch: pytest.MonkeyPatch) -> None:
    uploaded()
    with Session(engine) as session:
        article = session.get_one(Article, SLUG)
        article.status, article.approved, article.error = "failed", utc_now(), "LinkedIn is not connected"
        session.commit()
    items: list[Item] = []

    asyncio.run(publish_round(None, critic(monkeypatch, Verdict(passed=True, reason="ok"), items), utc_now(), True))

    assert state()["status"] == "rendered" and items == []


def test_every_channel_says_that_the_retrospeedlab_bot_wrote_the_article(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    uploaded()
    self_approved(monkeypatch, None)
    payloads = state()["payloads"]
    note = "Written by the RetroSpeedLab bot, an AI agent, from our own data and code history."
    commentary = payloads["linkedin"]["commentary"]

    assert payloads["website"][f"src/content/blog/{SLUG}.md"].split("---\n\n", 1)[1].startswith(f"*{note}*\n\n")
    assert payloads["devto"]["article"]["body_markdown"].startswith(f"*{note}*\n\n")
    # the feed preview shows only the first lines, so they carry the post itself
    assert commentary.startswith("Small files cost more than big data")
    assert commentary.endswith(f"\n\n{note}\n\nhttps://www.datenwissenschaften.com/blog/{SLUG}")


def test_little_text_escapes_reserved_characters_but_keeps_hashtags() -> None:
    assert little_text("a (b) [c] *d* _e_ #tag # f@g") == "a \\(b\\) \\[c\\] \\*d\\* \\_e\\_ #tag \\# f\\@g"


def suite_answers(sitemap: str, pulls: list[dict], branch: bool) -> dict[str, respx.Route]:
    content = {"content": b64encode(sitemap.encode()).decode()}
    respx.get(f"{SUITE}/contents/web/site/public/sitemap.xml", params={"ref": "main"}).respond(json=content)
    head = {"head": f"datenwissenschaften:{BRANCH}", "state": "all"}
    respx.get(f"{SUITE}/pulls", params=head).mock(side_effect=lambda _: httpx.Response(200, json=pulls))
    respx.get(f"{SUITE}/git/ref/heads/{BRANCH}").respond(200 if branch else 404, json={"object": {"sha": "branch"}})
    respx.get(f"{SUITE}/git/ref/heads/main").respond(json={"object": {"sha": "suite-head"}})
    respx.get(f"{SUITE}/git/commits/suite-head").respond(json={"tree": {"sha": "suite-tree"}})
    respx.post(f"{SUITE}/git/blobs", name="suite blobs").respond(json={"sha": "suite-blob"})
    tree = respx.post(f"{SUITE}/git/trees").respond(json={"sha": "suite-new-tree"})
    commits = respx.post(f"{SUITE}/git/commits").respond(json={"sha": "suite-new"})
    branches = respx.post(f"{SUITE}/git/refs").respond(201, json={})

    def opened(_: httpx.Request) -> httpx.Response:
        pulls.append(PULL)
        return httpx.Response(201, json=PULL)

    opening = respx.post(f"{SUITE}/pulls").mock(side_effect=opened)
    return {"tree": tree, "commits": commits, "branches": branches, "pulls": opening}


def channels_answer() -> tuple[respx.Route, respx.Route, respx.Route]:
    suite_answers(SITEMAP.read_text(), [], False)
    return website_answers()


def website_answers() -> tuple[respx.Route, respx.Route, respx.Route]:
    repository = "https://api.github.com/repos/datenwissenschaften/datenwissenschaften.github.io"
    respx.get(f"{repository}/git/ref/heads/main").respond(json={"object": {"sha": "head"}})
    respx.get(f"{repository}/git/commits/head").respond(json={"tree": {"sha": "tree"}})
    blobs = respx.post(f"{repository}/git/blobs").respond(json={"sha": "blob"})
    respx.post(f"{repository}/git/trees").respond(json={"sha": "new-tree"})
    respx.post(f"{repository}/git/commits").respond(json={"sha": "new"})
    moved = respx.patch(f"{repository}/git/refs/heads/main").respond(json={})
    page = respx.get(f"https://www.datenwissenschaften.com/blog/{SLUG}", name="page")
    page.side_effect = [httpx.Response(404), httpx.Response(200)]
    cover = respx.get(f"https://www.retrospeedlab.com/blog/{SLUG}/cover.jpg", name="suite cover")
    cover.respond(headers={"content-type": "image/jpeg"})
    upload = {"value": {"uploadUrl": "https://upload.linkedin.test/1", "image": "urn:li:image:1"}}
    respx.post("https://api.linkedin.com/rest/images").respond(json=upload)
    respx.put("https://upload.linkedin.test/1").respond(201)
    posts = respx.post("https://api.linkedin.com/rest/posts")
    posts.respond(201, headers={"x-restli-id": "urn:li:share:9"})
    devto = respx.post("https://dev.to/api/articles", name="devto")
    devto.respond(201, json={"id": 5, "url": "https://dev.to/me/post"})
    return blobs, moved, posts


def granted(days: int) -> None:
    with Session(engine) as session:
        session.add(
            LinkedInGrant(access_token="t", person="urn:li:person:me", expires=utc_now() + timedelta(days=days))
        )
        session.commit()


@respx.mock
def test_approval_commits_the_post_waits_for_the_page_and_then_posts_it(monkeypatch: pytest.MonkeyPatch) -> None:
    uploaded()
    granted(9)
    blobs, moved, _ = channels_answer()

    self_approved(monkeypatch, KEYS)
    waiting = state()
    self_approved(monkeypatch, KEYS)
    published = state()

    assert (waiting["status"], waiting["linkedin_url"]) == ("approved", None)
    assert (blobs.call_count, moved.call_count) == (3, 1)
    assert published["status"] == "published"
    assert published["linkedin_url"] == "https://www.linkedin.com/feed/update/urn:li:share:9/"
    assert published["devto_url"] == "https://dev.to/me/post"


SSO = SsoSettings(
    url="https://sso.example.com",
    secret="sso-secret",
    owner_id="1001",
    hosts=frozenset({"api.retrospeedlab.com"}),
    login=DiscordLogin("discord-client", "discord-secret"),
)


@respx.mock
def test_only_the_owner_connects_linkedin_and_only_from_a_started_connect() -> None:
    gate = Gate(SSO)
    linked = FastAPI()
    linked.include_router(articles_router(gate, KEYS, SSO.url))
    browser = TestClient(linked, base_url="https://api.retrospeedlab.com", follow_redirects=False)
    callback = {"code": "code", "state": "made-up"}

    stranger = browser.get("/articles/linkedin/callback", params=callback)
    assert (stranger.status_code, stranger.headers["location"].startswith(SSO.url)) == (303, True)

    browser.cookies.set(SESSION_COOKIE, gate.sign(SSO.owner_id, SESSION_SALT))
    assert browser.get("/articles/linkedin/callback", params=callback).status_code == 400
    started = browser.get("/articles/linkedin/connect")
    state = parse_qs(urlparse(started.headers["location"]).query)["state"][0]
    respx.post(TOKEN_URL).respond(json={"access_token": "linked", "expires_in": 3600})
    respx.get(USERINFO_URL).respond(json={"sub": "person-1"})

    connected = browser.get("/articles/linkedin/callback", params={"code": "code", "state": state})

    assert connected.status_code == 200 and "LinkedIn is connected" in connected.text
    assert browser.get("/articles/linkedin/callback", params={"code": "code", "state": state}).status_code == 400


@pytest.fixture
def linkedin_posts() -> Iterator[respx.Route]:
    with respx.mock:
        uploaded()
        yield channels_answer()[2]


@given("an approved article whose blog page is live after its commit")
def approved_article(linkedin_posts: respx.Route) -> None:
    assert linkedin_posts.call_count == 0


@given(parsers.parse("the LinkedIn sign-in {linkedin}"))
def linkedin_sign_in(linkedin: str) -> None:
    days = GRANT_DAYS[linkedin]
    if days is not None:
        granted(days)


@when("the publisher runs two rounds")
def two_rounds(monkeypatch: pytest.MonkeyPatch) -> None:
    self_approved(monkeypatch, KEYS)
    self_approved(monkeypatch, KEYS)


@then("the article is published without an error")
def published_without_error() -> None:
    assert (state()["status"], state()["error"]) == ("published", None)


@then("it is on the blog and dev.to")
def on_blog_and_devto() -> None:
    assert state()["blog_url"] == f"https://www.datenwissenschaften.com/blog/{SLUG}"
    assert state()["devto_url"] == "https://dev.to/me/post"


@then(parsers.parse("LinkedIn got {posts:d} posts and the article's LinkedIn link is {link}"))
def linkedin_link(linkedin_posts: respx.Route, posts: int, link: str) -> None:
    expected = {"set": "https://www.linkedin.com/feed/update/urn:li:share:9/", "empty": None}[link]
    assert (linkedin_posts.call_count, state()["linkedin_url"]) == (posts, expected)


@pytest.fixture
def suite_commit() -> Iterator[dict[str, respx.Route]]:
    with respx.mock:
        yield {}


@given(parsers.parse("an approved article and a suite sitemap that {listing}"))
def suite_sitemap(suite_commit: dict[str, respx.Route], listing: str) -> None:
    sitemap = SITEMAP.read_text()
    if listing == "already lists it":
        index = f"    <url>\n        {BLOG_INDEX}\n    </url>\n"
        sitemap = sitemap.replace(index, index + POST_ENTRY)
    uploaded()
    suite_commit.update(suite_answers(sitemap, [], False))
    suite_commit["website blobs"] = website_answers()[0]


@given(parsers.parse("an approved article whose suite already has {left}"))
def suite_left(suite_commit: dict[str, respx.Route], left: str) -> None:
    uploaded()
    pulls = {"its branch without a pull request": [], "its open pull request": [PULL]}[left]
    suite_commit.update(suite_answers(SITEMAP.read_text(), pulls, True))
    website_answers()


@given(parsers.parse("an article approved two hours ago whose suite pull request {pull}"))
def suite_pull(suite_commit: dict[str, respx.Route], pull: str) -> None:
    uploaded()
    with Session(engine) as session:
        article = session.get_one(Article, SLUG)
        article.status, article.approved = "approved", utc_now() - APPROVED_EARLIER
        session.commit()
    suite_commit.update(suite_answers(SITEMAP.read_text(), [PULLS[pull]], True))
    website_answers()


@given("an approved article and a suite that refuses the token")
def suite_refuses(suite_commit: dict[str, respx.Route]) -> None:
    suite_sitemap(suite_commit, "lists the blog index")
    respx.routes["suite blobs"].respond(403, json={"message": "Resource not accessible by personal access token"})


@given("an approved article whose suite branch GitHub refuses by a branch rule")
def suite_rule_refuses(suite_commit: dict[str, respx.Route], errors: list[str]) -> None:
    # the error log listens from here on, so it hears the round that follows
    assert errors == []
    suite_sitemap(suite_commit, "lists the blog index")
    suite_commit["branches"].respond(422, text=RULE_REFUSAL)


@then("the log keeps GitHub's reason")
def log_keeps_reason(errors: list[str]) -> None:
    assert any(f"GitHub refused POST {SUITE}/git/refs: {RULE_REFUSAL}" in line for line in errors)


@when("the publisher runs a round")
def one_round(monkeypatch: pytest.MonkeyPatch) -> None:
    self_approved(monkeypatch, KEYS)


@then(parsers.parse("the suite gets the post, its {images:d} images and the sitemap in one commit on main's head"))
def suite_files(suite_commit: dict[str, respx.Route], images: int) -> None:
    sent = json.loads(suite_commit["tree"].calls.last.request.content)["tree"]
    pictures = [f"web/site/public/blog/{SLUG}/{name}" for name in DRAFT["files"]]
    assert len(pictures) == images
    expected = [f"web/site/blog/posts/{SLUG}.md", *pictures, "web/site/public/sitemap.xml"]
    assert [entry["path"] for entry in sent] == expected
    assert suite_commit["commits"].call_count == 1
    assert json.loads(suite_commit["commits"].calls.last.request.content)["parents"] == ["suite-head"]


@then(parsers.parse("that commit starts the branch {branch} and one pull request asks to merge it into main"))
def suite_pull_request(suite_commit: dict[str, respx.Route], branch: str) -> None:
    started = json.loads(suite_commit["branches"].calls.last.request.content)
    asked = json.loads(suite_commit["pulls"].calls.last.request.content)
    assert (suite_commit["branches"].call_count, suite_commit["pulls"].call_count) == (1, 1)
    assert started == {"ref": f"refs/heads/{branch}", "sha": "suite-new"}
    assert (asked["head"], asked["base"], asked["title"]) == (branch, "main", f"feat(blog): {DRAFT['title']}")


@then("the suite pull request comes before the datenwissenschaften commit")
def suite_first() -> None:
    steps = [(call.request.method, call.request.url.path) for call in respx.calls]
    asked = steps.index(("POST", "/repos/datenwissenschaften/retro-speedlab-suite/pulls"))
    moved = steps.index(("PATCH", "/repos/datenwissenschaften/datenwissenschaften.github.io/git/refs/heads/main"))
    assert asked < moved
    assert not any(method == "PATCH" and "retro-speedlab-suite" in path for method, path in steps)


@then(parsers.parse("the suite gets {commits:d} commits, {branches:d} branches and {pulls:d} new pull requests"))
def suite_nothing_new(suite_commit: dict[str, respx.Route], commits: int, branches: int, pulls: int) -> None:
    made = (suite_commit[name].call_count for name in ("commits", "branches", "pulls"))
    assert tuple(made) == (commits, branches, pulls)


@then(parsers.parse("the article is {status} and its error is {error}"))
def article_error(status: str, error: str) -> None:
    assert (state()["status"], state()["error"]) == (status, ERRORS[error])


@then("datenwissenschaften.com has not got the post")
def website_waits(suite_commit: dict[str, respx.Route]) -> None:
    assert suite_commit["website blobs"].call_count == 0


@then("the sitemap lists the post once, right after the blog index")
def sitemap_entry() -> None:
    suite_blobs = f"{urlparse(SUITE).path}/git/blobs"
    blobs = [call.request for call in respx.calls if call.request.url.path == suite_blobs]
    sitemap = b64decode(json.loads(blobs[-1].content)["content"]).decode()
    assert sitemap.count(POST_ENTRY) == 1
    assert f"{BLOG_INDEX}\n    </url>\n{POST_ENTRY}" in sitemap


@given("an approved article whose RetroSpeedLab post is deployed in the third round")
def suite_post_deploys_late(suite_commit: dict[str, respx.Route]) -> None:
    uploaded()
    suite_answers(SITEMAP.read_text(), [], False)
    website_answers()
    app_page = httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"})
    cover = httpx.Response(200, headers={"content-type": "image/jpeg"})
    respx.routes["page"].side_effect = [httpx.Response(404), httpx.Response(200), httpx.Response(200)]
    respx.routes["suite cover"].side_effect = [app_page, app_page, cover]


@then("dev.to has not got the article")
def devto_waits() -> None:
    assert (respx.routes["devto"].call_count, state()["status"]) == (0, "approved")


@then("dev.to's canonical link, cover and first-published line point to the RetroSpeedLab post")
def devto_canonical() -> None:
    sent = json.loads(respx.routes["devto"].calls.last.request.content)["article"]
    post = f"https://www.retrospeedlab.com/blog/{SLUG}"
    assert (sent["canonical_url"], sent["main_image"]) == (post, f"{post}/cover.jpg")
    assert sent["body_markdown"].endswith(f"*First published on [www.retrospeedlab.com]({post}).*\n")
    assert state()["status"] == "published"


@respx.mock
def test_the_views_name_each_published_articles_dev_to_views() -> None:
    uploaded()
    with Session(engine) as session:
        article = session.get_one(Article, SLUG)
        article.status, article.devto_id = PUBLISHED, 5
        session.commit()
    viewed = FastAPI()
    viewed.include_router(articles_router(None, KEYS, None))
    published = [{"id": 5, "page_views_count": 120, "public_reactions_count": 3, "comments_count": 1}]
    respx.get("https://dev.to/api/articles/me/published").respond(json=published)

    assert TestClient(viewed).get("/articles/views", headers=UPLOAD).json() == {SLUG: 120}
    assert client.get("/articles/views", headers={"X-API-Key": "wrong"}).status_code == 401
