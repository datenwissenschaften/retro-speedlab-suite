from dataclasses import dataclass

from retrospeedlab.addresses import WWW_URL

SITE_URL = "https://www.datenwissenschaften.com"
BLOG_PATH = "/blog"
WEBSITE_REPOSITORY = "datenwissenschaften/datenwissenschaften.github.io"
WEBSITE_BRANCH = "main"
SUITE_ACCESS = '"Contents: read and write" and "Pull requests: read and write"'
WEBSITE_ACCESS = '"Contents: read and write"'
COVER = "cover.jpg"
ARTICLE = "article"
BOT_NOTE = "Written by the RetroSpeedLab bot, an AI agent, from our own data and code history."


@dataclass(slots=True, frozen=True)
class ArticleKeys:
    website_token: str
    linkedin_client_id: str
    linkedin_client_secret: str
    devto_key: str


def post_url(slug: str) -> str:
    return f"{SITE_URL}{BLOG_PATH}/{slug}"


def suite_post_url(slug: str) -> str:
    return f"{WWW_URL}{BLOG_PATH}/{slug}"


def file_path(slug: str, name: str) -> str:
    return f"{BLOG_PATH}/{slug}/{name}"
