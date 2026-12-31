import asyncio
from base64 import b64decode
from datetime import datetime, timedelta
from itertools import count
from typing import Any

import httpx
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.addresses import SUITE_REPOSITORY

from ..autonomy.critic import Critic
from ..autonomy.switch import paused
from ..database import as_utc, engine, utc_now
from . import blog, devto, linkedin
from .approval import approve_drafts, retry_failed
from .model import APPROVED, FAILED, PUBLISHED, RENDERED, Article, LinkedInGrant
from .settings import SUITE_ACCESS, WEBSITE_BRANCH, WEBSITE_REPOSITORY, ArticleKeys, post_url

PUBLISH_EVERY_SECONDS = 60
RETRY_ROUNDS = 60
KEY_NAMES = (
    f"WEBSITE_GITHUB_TOKEN ({SUITE_ACCESS} on {SUITE_REPOSITORY}), "
    "LINKEDIN_CLIENT_ID, LINKEDIN_CLIENT_SECRET and DEVTO_API_KEY"
)
# main's CI alone takes up to half an hour before the autodeploy can ship www
LIVE_WITHIN = timedelta(hours=1)
UNKNOWN_PERSON = "urn:li:person:{the owner's id from the LinkedIn sign-in}"
UNKNOWN_IMAGE = "urn:li:image:{returned by initializeUpload}"
FAILURES = (httpx.HTTPError, LookupError, TimeoutError)
WEBSITE_LATE = "the website still hasn't updated."
CHANGE_LOST = "the website change didn't go through."
# the publisher reaches GitHub, LinkedIn and dev.to; every other host it calls is one of the two blogs
SITES = (("github.com", "GitHub"), ("linkedin.com", "LinkedIn"), ("dev.to", "dev.to"))
WEBSITE = "the website"


def payloads(article: Article, person: str) -> dict[str, Any]:
    files = blog.website_files(article, as_utc(article.approved).date())
    markdown = next(path for path in files if path.endswith(".md"))
    return {
        "website": {
            "repository": WEBSITE_REPOSITORY,
            "branch": WEBSITE_BRANCH,
            "message": blog.commit_message(article),
            "files": {path: f"{len(b64decode(content))} bytes" for path, content in files.items()},
            markdown: b64decode(files[markdown]).decode(),
        },
        "linkedin": linkedin.post_body(article, person, UNKNOWN_IMAGE),
        "devto": devto.article_body(article),
    }


def site(error: httpx.HTTPError) -> str:
    host = error.request.url.host
    return next((name for domain, name in SITES if host.endswith(domain)), WEBSITE)


# the owner reads one plain reason in their channel; the log and Bugsink keep the error itself
def owner_reason(error: httpx.HTTPError | LookupError | TimeoutError) -> str:
    if isinstance(error, TimeoutError):
        return WEBSITE_LATE
    if isinstance(error, LookupError):
        return CHANGE_LOST
    if isinstance(error, httpx.HTTPStatusError):
        return f"{site(error)} won't let me post it yet."
    return f"{site(error)} isn't answering."


def current_grant(session: Session, now: datetime) -> LinkedInGrant | None:
    grant = session.scalars(select(LinkedInGrant).order_by(LinkedInGrant.id.desc())).first()
    if grant is None or as_utc(grant.expires) <= now:
        return None
    return grant


async def advance(session: Session, article: Article, keys: ArticleKeys, now: datetime) -> None:
    branch = blog.suite_branch(article.slug)
    if article.blog_url is None:
        day, message = as_utc(article.approved).date(), blog.commit_message(article)
        sitemap = await blog.suite_sitemap(keys.website_token)
        await blog.propose(keys.website_token, branch, blog.suite_files(article, day, sitemap), message)
        await blog.commit(keys.website_token, WEBSITE_REPOSITORY, blog.website_files(article, day), message)
        article.blog_url = post_url(article.slug)
        session.commit()
    if not article.live:
        if not await blog.is_live(article.slug):
            merged = await blog.merged(keys.website_token, branch)
            # an open pull request waits for CI and the steward; only the deploy after its merge has a deadline
            if merged is not None and now - merged > LIVE_WITHIN:
                raise TimeoutError(f"{article.slug} is not on both blogs; check both websites' deploys")
            return
        article.live = True
        session.commit()
    grant = current_grant(session, now) if article.linkedin_url is None else None
    if grant is not None:
        article.linkedin_url = await linkedin.post(article, grant.access_token, grant.person)
        session.commit()
    if article.devto_url is None:
        article.devto_id, article.devto_url = await devto.post(article, keys.devto_key)
    article.status, article.published = PUBLISHED, now
    session.commit()
    channels = "the blog and dev.to, not LinkedIn" if article.linkedin_url is None else "the blog, LinkedIn and dev.to"
    logger.success(f"Articles: {article.title} is on {channels}")


async def publish_approved(keys: ArticleKeys | None) -> None:
    with Session(engine) as session:
        for article in session.scalars(select(Article).where(Article.status == APPROVED)):
            if keys is None:
                article.payloads, article.status = payloads(article, UNKNOWN_PERSON), RENDERED
                session.commit()
                logger.info(f"Articles: {article.slug} rendered in dry run; nothing was sent")
                continue
            try:
                await advance(session, article, keys, utc_now())
            except FAILURES as error:
                article.status, article.error = FAILED, owner_reason(error)
                session.commit()
                logger.error(f"Articles: publishing {article.slug} stopped: {error!r}")


async def publish_round(keys: ArticleKeys | None, critic: Critic, now: datetime, retry: bool) -> None:
    with Session(engine) as session:
        if paused(session):
            return
        if retry:
            retry_failed(session)
        await approve_drafts(session, critic, now)
    await publish_approved(keys)


async def publish_articles(keys: ArticleKeys | None, critic: Critic) -> None:
    if keys is None:
        logger.info(f"Articles publish in dry run: set {KEY_NAMES}")
    for round_number in count():
        await publish_round(keys, critic, utc_now(), round_number % RETRY_ROUNDS == 0)
        await asyncio.sleep(PUBLISH_EVERY_SECONDS)
