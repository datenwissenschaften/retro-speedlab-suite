import asyncio
from datetime import timedelta

import httpx
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab import topics

from ..database import as_utc, engine, utc_now
from ..lakehouse.outbox import publish
from . import devto
from .model import PUBLISHED, Article
from .settings import ArticleKeys

METRICS_TOPIC = topics.ARTICLE_METRICS
DEVTO = "devto"
MEASURED_FOR = timedelta(days=90)
MEASURE_EVERY_SECONDS = 6 * 3600


async def measure(keys: ArticleKeys) -> None:
    with Session(engine) as session:
        since = utc_now() - MEASURED_FOR
        query = select(Article).where(Article.status == PUBLISHED, Article.published > since)
        measured = [article for article in session.scalars(query) if article.devto_id is not None]
        if not measured:
            return
        reach = await devto.reach(keys.devto_key)
        for article in measured:
            found = reach[article.devto_id]
            payload = {
                "slug": article.slug,
                "title": article.title,
                "tags": article.tags,
                "channel": DEVTO,
                "url": article.devto_url,
                "published": as_utc(article.published).isoformat(),
                "views": found.views,
                "reactions": found.reactions,
                "comments": found.comments,
                "measured": utc_now().isoformat(),
            }
            publish(session, METRICS_TOPIC, f"{article.slug}/{DEVTO}", payload)
        session.commit()


async def measure_articles(keys: ArticleKeys) -> None:
    while True:
        try:
            await measure(keys)
        except (httpx.HTTPError, KeyError) as error:
            logger.warning(f"Articles: dev.to reach was not measured: {error!r}")
        await asyncio.sleep(MEASURE_EVERY_SECONDS)
