import json
from base64 import b64encode
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loguru import logger
from repo_steward.discord import Channel

from retrospeedlab.addresses import API_URL
from retrospeedlab.articles import attachments
from retrospeedlab.articles.api import ArticleApi
from retrospeedlab.articles.board import CARD_FILE, kept
from retrospeedlab.articles.brand import brand_of
from retrospeedlab.articles.card import Shown, article_card
from retrospeedlab.articles.facts import facts_text, gathered, history, known, shown_text, unverified
from retrospeedlab.articles.figures import rendered
from retrospeedlab.articles.preview import preview
from retrospeedlab.articles.settings import ArticleSettings
from retrospeedlab.articles.writer import COVER, Draft, cover, prompt, written

FILES_NOTE = (
    "The draft in full: open preview.html to read it as it will look, with the cover and figures; the rest are its "
    "source files."
)


@dataclass(slots=True, frozen=True)
class Drafting:
    articles: ArticleSettings
    api: ArticleApi
    channel: Channel
    mirror: Path
    cwd: Path
    folder: Path


def body(draft: Draft, files: dict[str, bytes]) -> dict[str, object]:
    return {
        "title": draft.title,
        "description": draft.description,
        "tags": draft.tags,
        "cover_alt": draft.cover_alt,
        "markdown": draft.markdown,
        "linkedin": draft.linkedin,
        "files": {name: b64encode(data).decode() for name, data in files.items()},
    }


def checked_text(draft: Draft) -> str:
    return "\n".join(
        [draft.title, draft.description, draft.markdown, draft.linkedin, *map(shown_text, draft.figures.values())]
    )


def draft_article(drafting: Drafting) -> str:
    articles = drafting.articles
    facts = gathered(API_URL, articles.facts)
    log = history(drafting.mirror, articles.history_days)
    request = prompt(drafting.api.titles(), facts_text(facts), log, articles.history_days)
    return upload_draft(drafting, request, facts, log)


def upload_draft(drafting: Drafting, request: str, facts: dict[str, Any], sources: str) -> str:
    api, channel = drafting.api, drafting.channel
    brand = brand_of(drafting.mirror)
    draft = written(drafting.articles, drafting.cwd, request)
    if numbers := unverified(checked_text(draft), known(facts, sources)):
        raise ValueError(f"The draft {draft.slug} holds numbers found in none of its sources: {numbers}")
    figures = {name: rendered(svg) for name, svg in draft.figures.items()}
    files = {COVER: cover(draft.cover_prompt, brand), **figures}
    api.upload(draft.slug, body(draft, files))
    shown = Shown(draft.title, draft.description, draft.linkedin, len(draft.markdown.split()))
    folder = drafting.folder / draft.slug
    if (folder / CARD_FILE).is_file():
        channel.delete(json.loads((folder / CARD_FILE).read_text(encoding="utf-8"))["message"])
    message = channel.send(article_card(shown, api.state(draft.slug)))
    channel.thread(message, draft.title)
    attached = {
        f"{draft.slug}.md": draft.markdown.encode(),
        "linkedin.txt": draft.linkedin.encode(),
        "facts.json": facts_text(facts).encode(),
        "preview.html": preview(draft, files),
        **files,
    }
    attachments.attach(channel.inside(message), FILES_NOTE, attached)
    kept(folder, message, shown)
    logger.success(f"Article draft {draft.slug} waits for the critic")
    return draft.slug
