from base64 import b64decode
from datetime import datetime, timedelta

from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..autonomy.critic import JPEG, Critic, Image, Item
from .model import APPROVED, DISMISSED, DRAFT, FAILED, PUBLISHED, RENDERED, Article
from .settings import COVER

# the Monday and Thursday articles and two open-source launches
WEEKLY_ARTICLES = 4
WEEK = timedelta(days=7)
GONE_OUT = (APPROVED, RENDERED, PUBLISHED, FAILED)
ARTICLE_ITEM = "blog article with its LinkedIn post and cover image"
ARTICLE_FACTS = (
    "Every number above ten in it was found in the studio's data, its git history or the README of the repository it "
    "launches before upload."
)


def article_item(article: Article) -> Item:
    text = "\n\n".join(
        [f"Title: {article.title}", f"Description: {article.description}", article.markdown, article.linkedin]
    )
    return Item(ARTICLE_ITEM, ARTICLE_FACTS, text, [Image(JPEG, b64decode(article.files[COVER]))])


def week_is_full(session: Session, now: datetime) -> bool:
    recent = select(func.count()).where(Article.status.in_(GONE_OUT), Article.approved > now - WEEK)
    return session.scalars(recent).one() >= WEEKLY_ARTICLES


async def approve_drafts(session: Session, critic: Critic, now: datetime) -> None:
    for article in session.scalars(select(Article).where(Article.status == DRAFT).order_by(Article.created)):
        if week_is_full(session, now):
            return
        verdict = await critic.review(article_item(article))
        if verdict.passed:
            article.status, article.approved, article.error = APPROVED, now, None
        else:
            article.status, article.error = DISMISSED, f"Held by the critic: {verdict.reason}"
        session.commit()
        logger.info(f"Articles: {article.slug} is {article.status} by the critic: {verdict.reason}")


def retry_failed(session: Session) -> None:
    for article in session.scalars(select(Article).where(Article.status == FAILED)):
        article.status = APPROVED
        logger.info(f"Articles: {article.slug} retries the step that stopped: {article.error}")
    session.commit()
