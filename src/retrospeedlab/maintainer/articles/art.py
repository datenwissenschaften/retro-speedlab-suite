import json
import re
from dataclasses import dataclass
from pathlib import Path

import httpx
import yaml
from loguru import logger

from retrospeedlab.maintainer.articles.brand import Brand
from retrospeedlab.maintainer.articles.facts import NUMBER, shown_text
from retrospeedlab.maintainer.articles.figures import png_name, rendered
from retrospeedlab.maintainer.articles.writer import COVER, FENCE, FIGURE_STYLE, answered, cover
from retrospeedlab.maintainer.settings import ArticleSettings

WEBSITE = "https://raw.githubusercontent.com/datenwissenschaften/datenwissenschaften.github.io/main"
POST = "/src/content/blog/{slug}.md"
POST_FILE = "/public/blog/{slug}/{name}"
TIMEOUT_SECONDS = 60.0
FRONT_MATTER = "---\n"
RESTYLE = """Restyle these SVG figures of a published article to the Retro Speedlab palette: {style}.
Keep every shape, number and text exactly as it is and change only colours and fonts; each stays a standalone SVG of
1200 by 675 with no external references. Answer with one JSON object that maps each file name to its restyled SVG and
nothing else.

{figures}"""


@dataclass(slots=True, frozen=True)
class Published:
    markdown: str
    cover_alt: str
    figures: dict[str, str]


def figure_link(slug: str) -> re.Pattern[str]:
    return re.compile(rf"\]\(/blog/{re.escape(slug)}/([a-z0-9-]+\.svg)\)")


def published(client: httpx.Client, slug: str) -> Published:
    markdown = client.get(POST.format(slug=slug)).raise_for_status().text
    front = yaml.safe_load(markdown.split(FRONT_MATTER)[1])
    names = figure_link(slug).findall(markdown)
    figures = {name: client.get(POST_FILE.format(slug=slug, name=name)).raise_for_status().text for name in names}
    return Published(markdown, front["coverAlt"], figures)


def pngified(markdown: str, slug: str) -> str:
    return figure_link(slug).sub(lambda link: f"](/blog/{slug}/{png_name(link[1])})", markdown)


def restyled(settings: ArticleSettings, cwd: Path, figures: dict[str, str]) -> dict[str, str]:
    listed = "\n\n".join(f"{name}:\n{svg}" for name, svg in figures.items())
    answer = answered(settings, cwd, RESTYLE.format(style=FIGURE_STYLE, figures=listed))
    styled = json.loads(FENCE.sub("", answer.strip()))
    for name, svg in figures.items():
        if NUMBER.findall(shown_text(styled[name])) != NUMBER.findall(shown_text(svg)):
            raise ValueError(f"Restyling changed the numbers of {name}")
    return {name: styled[name] for name in figures}


def redo_art(settings: ArticleSettings, brand: Brand, cwd: Path, slug: str, out: Path) -> None:
    with httpx.Client(base_url=WEBSITE, timeout=TIMEOUT_SECONDS) as client:
        article = published(client, slug)
    figures = {png_name(name): rendered(svg) for name, svg in restyled(settings, cwd, article.figures).items()}
    files = {f"{slug}.md": pngified(article.markdown, slug).encode(), COVER: cover(article.cover_alt, brand), **figures}
    out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (out / name).write_bytes(data)
    logger.success(f"The brand art of {slug} is in {out}: {', '.join(files)}")
