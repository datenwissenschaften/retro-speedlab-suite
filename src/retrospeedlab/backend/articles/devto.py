from dataclasses import dataclass
from typing import Any

import httpx

from retrospeedlab.utm import utm_links

from .model import Article
from .settings import ARTICLE, BLOG_PATH, BOT_NOTE, COVER, SITE_URL, file_path, post_url

API = "https://dev.to/api"
DEVTO = "devto"
ACCEPT = "application/vnd.forem.api-v1+json"
TIMEOUT_SECONDS = 60.0
PAGE_SIZE = 1000
FIRST_PUBLISHED = "*First published on [datenwissenschaften.com]({url}).*"


@dataclass(slots=True, frozen=True)
class Reach:
    views: int
    reactions: int
    comments: int


def client(key: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=API, headers={"api-key": key, "Accept": ACCEPT}, timeout=TIMEOUT_SECONDS)


def article_body(article: Article) -> dict[str, Any]:
    markdown = article.markdown.strip().replace(f"]({BLOG_PATH}/", f"]({SITE_URL}{BLOG_PATH}/")
    markdown = utm_links(markdown, DEVTO, ARTICLE, article.slug)
    return {
        "article": {
            "title": article.title,
            "body_markdown": f"*{BOT_NOTE}*\n\n{markdown}\n\n{FIRST_PUBLISHED.format(url=post_url(article.slug))}\n",
            "published": True,
            "canonical_url": post_url(article.slug),
            "main_image": f"{SITE_URL}{file_path(article.slug, COVER)}",
            "description": article.description,
            "tags": article.tags,
        }
    }


async def post(article: Article, key: str) -> tuple[int, str]:
    async with client(key) as devto:
        created = (await devto.post("/articles", json=article_body(article))).raise_for_status().json()
    return created["id"], created["url"]


async def reach(key: str) -> dict[int, Reach]:
    async with client(key) as devto:
        published = await devto.get("/articles/me/published", params={"per_page": PAGE_SIZE})
    return {
        found["id"]: Reach(found["page_views_count"], found["public_reactions_count"], found["comments_count"])
        for found in published.raise_for_status().json()
    }
