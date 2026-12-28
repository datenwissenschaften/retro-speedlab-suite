from base64 import b64encode
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loguru import logger

from retrospeedlab.addresses import API_URL
from retrospeedlab.articles.api import ArticleApi
from retrospeedlab.articles.board import kept
from retrospeedlab.articles.brand import brand_of
from retrospeedlab.articles.card import Shown
from retrospeedlab.articles.facts import facts_text, gathered, history, known, shown_text, unverified
from retrospeedlab.articles.figures import rendered
from retrospeedlab.articles.preview import preview
from retrospeedlab.articles.settings import ArticleSettings
from retrospeedlab.articles.titles import STYLES, title_style
from retrospeedlab.articles.titles import record as record_style
from retrospeedlab.articles.topics import Suggest, record, searched_topic, topic_text
from retrospeedlab.articles.writer import COVER, Draft, cover, prompt, written


@dataclass(slots=True, frozen=True)
class Drafting:
    articles: ArticleSettings
    api: ArticleApi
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


def draft_article(drafting: Drafting, draw: float, style_draw: float, suggest: Suggest) -> str:
    articles = drafting.articles
    facts = gathered(API_URL, articles.facts)
    log = history(drafting.mirror, articles.history_days)
    picked = searched_topic(drafting.folder, draw, suggest)
    style = title_style(drafting.folder, style_draw, drafting.api.views())
    topic = f"{topic_text(picked)} {STYLES[style]}"
    request = prompt(drafting.api.titles(), facts_text(facts), log, articles.history_days, topic)
    slug = upload_draft(drafting, request, facts, log)
    record(drafting.folder, slug, None if picked is None else picked[0])
    record_style(drafting.folder, slug, style)
    return slug


def upload_draft(drafting: Drafting, request: str, facts: dict[str, Any], sources: str) -> str:
    api = drafting.api
    brand = brand_of(drafting.mirror)
    draft = written(drafting.articles, drafting.cwd, request)
    if numbers := unverified(checked_text(draft), known(facts, sources)):
        raise ValueError(f"The draft {draft.slug} holds numbers found in none of its sources: {numbers}")
    figures = {name: rendered(svg) for name, svg in draft.figures.items()}
    files = {COVER: cover(draft.cover_prompt, brand), **figures}
    api.upload(draft.slug, body(draft, files))
    folder = drafting.folder / draft.slug
    kept(folder, Shown(draft.title, draft.description, draft.linkedin, len(draft.markdown.split())))
    # the owner reads the draft in full from here: preview.html shows it with its cover and figures
    kept_files = {
        f"{draft.slug}.md": draft.markdown.encode(),
        "linkedin.txt": draft.linkedin.encode(),
        "facts.json": facts_text(facts).encode(),
        "preview.html": preview(draft, files),
        **files,
    }
    for name, data in kept_files.items():
        (folder / name).write_bytes(data)
    logger.success(f"Article draft {draft.slug} waits for the critic")
    return draft.slug
