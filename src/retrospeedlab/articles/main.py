import time
from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Annotated

import httpx
import sentry_sdk
import typer
from loguru import logger
from repo_steward.discord import Channel
from repo_steward.environment import secret, setup_logging

from retrospeedlab.addresses import API_URL
from retrospeedlab.articles import codex
from retrospeedlab.articles.api import ArticleApi
from retrospeedlab.articles.art import redo_art
from retrospeedlab.articles.board import ArticleBoard
from retrospeedlab.articles.brand import brand_of
from retrospeedlab.articles.launches import Launch, draft_launch, launch_next, public_readme
from retrospeedlab.articles.mirror import synced
from retrospeedlab.articles.settings import (
    ARTICLES,
    DISCORD_PROMOTION_CHANNEL,
    DISCORD_TOKEN,
    FOLDER,
    GITHUB_TOKEN,
    LOG_LEVEL,
    LOGS,
    MIRROR,
    POLL_SECONDS,
    SESSION_DIR,
    UPLOAD_KEY,
)
from retrospeedlab.articles.weekly import Drafting, draft_article

ARTICLE_LOG = "article.log"
BOARD_LOG = "article-board.log"
BOARD_FAILURES = (httpx.HTTPError,)

app = typer.Typer(no_args_is_help=True)


def logging_to(name: str) -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    setup_logging(LOG_LEVEL, LOGS / name)


# a detached run that dies must still reach Bugsink before the process ends
def reported(what: str, work: Callable[[], object]) -> None:
    try:
        work()
    except Exception as error:
        logger.opt(exception=error).error(f"{what} failed: {error!r}")
        sentry_sdk.flush()
        raise


def mirror() -> Path:
    codex.require_sign_in()
    return synced(MIRROR, secret(GITHUB_TOKEN))


def promotion() -> Channel:
    return Channel(secret(DISCORD_TOKEN), secret(DISCORD_PROMOTION_CHANNEL))


def drafting() -> Drafting:
    return Drafting(ARTICLES, ArticleApi(API_URL, secret(UPLOAD_KEY)), promotion(), mirror(), SESSION_DIR, FOLDER)


def write_launch(launch: Launch, readme: str) -> str:
    return draft_launch(drafting(), launch, readme)


@app.command()
def article() -> None:
    logging_to(ARTICLE_LOG)
    reported("The weekly article", lambda: draft_article(drafting()))


@app.command()
def launch() -> None:
    logging_to(ARTICLE_LOG)
    today = datetime.now(UTC).date()
    reported("The launch article", partial(launch_next, FOLDER, today, public_readme, write_launch))


@app.command()
def art(slug: Annotated[str, typer.Argument()], out: Annotated[Path, typer.Option()]) -> None:
    logging_to(ARTICLE_LOG)
    reported(f"The art of {slug}", lambda: redo_art(ARTICLES, brand_of(mirror()), SESSION_DIR, slug, out))


@app.command()
def board() -> None:
    logging_to(BOARD_LOG)
    cards = ArticleBoard(promotion(), ArticleApi(API_URL, secret(UPLOAD_KEY)), FOLDER, ARTICLES.renew_days)
    while True:
        try:
            cards.poll()
        except BOARD_FAILURES as error:
            logger.warning(f"The article cards were not followed: {error!r}")
        time.sleep(POLL_SECONDS)
