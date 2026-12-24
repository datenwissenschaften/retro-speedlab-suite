import asyncio
import json
import re
import subprocess
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from loguru import logger
from repo_steward.agent import answer_options, work
from repo_steward.environment import redacted, secret
from repo_steward.limits import UsageLimit
from tenacity import retry, retry_if_exception_type, stop_after_attempt

from retrospeedlab.articles import codex
from retrospeedlab.articles.brand import Brand
from retrospeedlab.articles.figures import png_name
from retrospeedlab.articles.settings import ArticleSettings
from retrospeedlab.brand import IMITATION_RULE

PROMPT = Path(__file__).with_name("ARTICLE.md")
WRITING = Path(__file__).with_name("WRITING.md")
FENCE = re.compile(r"^```(?:json)?\s*|\s*```$")
NOT_SLUG = re.compile(r"[^a-z0-9]+")
LONGEST_SLUG = 64
COVER = "cover.jpg"
COVER_SIZE = "scale=1600:900:force_original_aspect_ratio=increase,crop=1600:900"
COVER_LIMIT = ("timeout", "--kill-after=30", "15m")
IMAGE = ("codex", "exec", "--ephemeral", "--sandbox", "read-only", "--skip-git-repo-check", "--color", "never")
GENERATED = "generated_images"
FAILURE_TAIL = 300
COVER_REQUEST = """Use your image generation tool to create one wide 16:9 cover illustration. {prompt}
Draw it in the RetroSpeedLab brand style: {style}
Attached reference images: {references}. The robots are the brass robots of the reference images, with glowing mint
screen faces and pixel smiles.
{imitation} Framed screens and wall pictures show only abstract pixel patterns or the article's own subject.
Strictly no text, letters, numbers, logos or user interfaces. Reply only with the path of the generated file."""
FIGURE_STYLE = (
    "dark background #1d171c, brass lines and labels #e6b85c, mint highlights #61e7cf, ivory text #fff0b8, "
    'font-family "\'Josefin Sans\', sans-serif" for text and "Silkscreen, sans-serif" for short pixel labels'
)
IMAGE_LINK = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")


@dataclass(slots=True, frozen=True)
class Draft:
    slug: str
    title: str
    description: str
    tags: list[str]
    cover_alt: str
    cover_prompt: str
    markdown: str
    linkedin: str
    figures: dict[str, str]


def slug_of(title: str) -> str:
    slug = NOT_SLUG.sub("-", title.lower()).strip("-")
    return slug if len(slug) <= LONGEST_SLUG else slug[:LONGEST_SLUG].rsplit("-", 1)[0]


# the shared rules go in first, so their own placeholders are filled with the rest
def filled(template: Path, values: dict[str, str]) -> str:
    text = template.read_text(encoding="utf-8")
    shared = {"writing": WRITING.read_text(encoding="utf-8").rstrip(), "figure_style": FIGURE_STYLE}
    for name, value in {**shared, **values}.items():
        text = text.replace(f"{{{name}}}", value)
    return text


def titles_list(published: list[str]) -> str:
    return "\n".join(f"- {title}" for title in published) or "- none yet"


def prompt(published: list[str], facts: str, log: str, days: int, topic: str) -> str:
    values = {"days": str(days), "published": titles_list(published), "facts": facts, "history": log, "topic": topic}
    return filled(PROMPT, values)


def drafted(answer: str) -> Draft:
    document = json.loads(FENCE.sub("", answer.strip()))
    slug = slug_of(document["title"])
    markdown = document["markdown"]
    figures = {png_name(name): svg for name, svg in document["figures"].items()}
    for name in document["figures"]:
        markdown = markdown.replace(f"]({name})", f"](/blog/{slug}/{png_name(name)})")
    shown = [image.removeprefix(f"/blog/{slug}/") for image in IMAGE_LINK.findall(markdown)]
    if missing := [image for image in shown if image not in figures]:
        raise ValueError(f"The draft shows images it did not draw: {missing}")
    return Draft(
        slug=slug,
        title=document["title"],
        description=document["description"],
        tags=document["tags"],
        cover_alt=document["cover_alt"],
        cover_prompt=document["cover_prompt"],
        markdown=markdown,
        linkedin=document["linkedin"],
        figures=figures,
    )


def codex_draft(request: str, minutes: int) -> str:
    limit = ("timeout", "--kill-after=60", f"{minutes}m")
    with TemporaryDirectory() as folder:
        command = [*limit, "codex", *codex.READ_ONLY, "--skip-git-repo-check", "--cd", folder, "-"]
        result = subprocess.run(command, input=request.encode(), capture_output=True, env=codex.environment())
    output = result.stdout.decode(errors="replace").strip()
    if result.returncode != 0:
        error = result.stderr.decode(errors="replace")
        if (usage := codex.usage_limit(error[-codex.LIMIT_TAIL :], datetime.now(UTC))) is not None:
            raise usage
        raise RuntimeError(
            f"Codex article drafting failed ({result.returncode}): {redacted(error)[-FAILURE_TAIL:].strip()}"
        )
    return output


def answered(settings: ArticleSettings, cwd: Path, request: str) -> str:
    options = answer_options(settings.model, cwd)
    try:
        answer = asyncio.run(work(request, options, settings.minutes))
    except UsageLimit as limit:
        logger.warning(f"{limit}; asking Codex instead")
        answer = codex_draft(request, settings.minutes)
    if not answer:
        raise RuntimeError("The article session gave no answer")
    return answer


@retry(
    retry=retry_if_exception_type(json.JSONDecodeError),
    stop=stop_after_attempt(2),
    before_sleep=lambda _: logger.warning("Article drafting returned invalid JSON; retrying the draft"),
    reraise=True,
)
def written(settings: ArticleSettings, cwd: Path, request: str) -> Draft:
    return drafted(answered(settings, cwd, request))


def cover_request(description: str, brand: Brand) -> str:
    references = ", ".join(brand.references)
    return COVER_REQUEST.format(prompt=description, style=brand.style, references=references, imitation=IMITATION_RULE)


def cover(description: str, brand: Brand) -> bytes:
    started = time.time()
    with TemporaryDirectory() as folder:
        attached: list[str] = []
        for name, image in brand.references.items():
            (Path(folder) / name).write_bytes(image)
            attached += ["--image", str(Path(folder) / name)]
        command = [*COVER_LIMIT, *IMAGE, "--cd", folder, *attached, "--", cover_request(description, brand)]
        result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, env=codex.environment())
        output = (result.stdout + result.stderr).decode(errors="replace")
        if (limit := codex.usage_limit(output, datetime.now(UTC))) is not None:
            raise limit
        images = Path(secret(codex.CODEX_HOME)) / GENERATED
        made = [image for image in images.glob("*/*.png") if image.stat().st_mtime >= started]
        if result.returncode != 0 or not made:
            raise RuntimeError(f"Codex made no cover: {redacted(output)[-FAILURE_TAIL:].strip()}")
        jpeg = Path(folder) / COVER
        newest = max(made, key=lambda image: image.stat().st_mtime)
        ffmpeg = ["ffmpeg", "-loglevel", "error", "-i", str(newest), "-vf", COVER_SIZE, "-q:v", "3", str(jpeg)]
        subprocess.run(ffmpeg, check=True)
        return jpeg.read_bytes()
