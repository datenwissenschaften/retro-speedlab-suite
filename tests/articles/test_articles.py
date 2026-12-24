import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import pytest
from claude_agent_sdk import ClaudeAgentOptions
from loguru import logger
from repo_steward.limits import CLAUDE, UsageLimit

from retrospeedlab.articles import main as articles_main
from retrospeedlab.articles import writer
from retrospeedlab.articles.api import ArticleApi
from retrospeedlab.articles.art import pngified, published
from retrospeedlab.articles.brand import Brand, style_of
from retrospeedlab.articles.facts import known, shown_text, unverified
from retrospeedlab.articles.figures import rendered
from retrospeedlab.articles.preview import preview
from retrospeedlab.articles.settings import ArticleSettings
from retrospeedlab.articles.writer import drafted, slug_of

SLUG = "small-files-slow-uplink"


def test_numbers_must_come_from_the_facts_or_the_history_in_any_usual_unit() -> None:
    sources = known({"jobs": [{"seconds": 456.797351, "rows": 1345540}]}, "chain 37–40 min before, 13.3 min after")
    text = (
        "Gold took 7.6 minutes over 1,345,540 rows; the chain fell from 40 to 13.3 minutes, not 12.9, on two servers."
    )

    assert unverified(text, sources) == ["12.9"]
    assert (
        shown_text('<svg width="1200"><rect x="340"/><text x="60" font-size="30">13.3 min</text></svg>') == "13.3 min"
    )


def test_a_total_of_a_facts_table_is_a_sourced_number() -> None:
    rows = [
        {"game": "blinkwisp", "side": "ai", "replays": 8},
        {"game": "counterfall", "side": "ai", "replays": 7},
        {"game": "counterfall", "side": "human", "replays": 1, "won": True},
    ]
    sources = known({"lakehouse/verification": rows}, "")

    assert unverified("The AI replayed 15 runs, 16 in all, never 23.", sources) == ["23"]


def test_a_character_reference_is_not_a_number_the_draft_claims() -> None:
    text = shown_text("<svg><text x='290' y='160'>&#160;</text><text>40&#x2009;min</text></svg>") + " 37&nbsp;min"

    assert unverified(text, known({}, "40 37")) == []


def test_a_draft_names_its_figures_under_its_own_blog_folder() -> None:
    answer = {
        "title": "Small files, slow uplink: a lakehouse on two servers!",
        "description": "d",
        "tags": ["spark"],
        "cover_alt": "a",
        "cover_prompt": "p",
        "markdown": "## Chain\n\n![The chain](chain.svg)",
        "linkedin": "l",
        "figures": {"chain.svg": "<svg/>"},
    }
    draft = drafted(f"```json\n{json.dumps(answer)}\n```")

    assert draft.slug == "small-files-slow-uplink-a-lakehouse-on-two-servers"
    assert (
        draft.markdown == "## Chain\n\n![The chain](/blog/small-files-slow-uplink-a-lakehouse-on-two-servers/chain.png)"
    )
    assert draft.figures == {"chain.png": "<svg/>"}
    assert len(slug_of("word " * 40)) <= 64
    with pytest.raises(ValueError, match="did not draw"):
        drafted(json.dumps({**answer, "markdown": "![The chain](chain.svg) ![Missing](missing.svg)"}))


def test_the_preview_page_shows_the_article_with_its_figure_and_cover_inline() -> None:
    answer = {
        "title": "T",
        "description": "d",
        "tags": ["spark"],
        "cover_alt": "a",
        "cover_prompt": "p",
        "markdown": "## Chain\n\n![The chain](chain.svg)",
        "linkedin": "l",
        "figures": {"chain.svg": "<svg/>"},
    }
    draft = drafted(f"```json\n{json.dumps(answer)}\n```")
    page = preview(draft, {"cover.jpg": b"jpeg", "chain.png": b"png"}).decode()
    assert "<h2>Chain</h2>" in page
    assert "data:image/png;base64," in page
    assert "data:image/jpeg;base64," in page
    assert "/blog/" not in page


def test_article_drafting_uses_read_only_codex_when_claude_hits_its_quota(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    answer = json.dumps(
        {
            "title": "Small files, slow uplink",
            "description": "d",
            "tags": ["spark"],
            "cover_alt": "a",
            "cover_prompt": "p",
            "markdown": "## Chain",
            "linkedin": "l",
            "figures": {},
        }
    )
    request = "Draft from these gathered facts."

    async def limited(prompt: str, options: ClaudeAgentOptions, minutes: int) -> str:
        assert (prompt, options.cwd, minutes) == (request, tmp_path, 4)
        raise UsageLimit(CLAUDE, datetime(2026, 12, 1, 3, 5, tzinfo=UTC))

    def run(
        command: list[str], *, input: bytes, capture_output: bool, env: dict[str, str]
    ) -> subprocess.CompletedProcess[bytes]:
        assert command[:4] == ["timeout", "--kill-after=60", "4m", "codex"]
        assert command[command.index("--sandbox") + 1] == "read-only"
        assert Path(command[command.index("--cd") + 1]).parent == tmp_path
        assert command[-1] == "-"
        assert input == request.encode()
        assert capture_output
        assert env == {"PATH": "/bin"}
        return subprocess.CompletedProcess(command, 0, answer.encode(), b"")

    monkeypatch.setattr(writer, "work", limited)
    monkeypatch.setattr(writer.codex, "environment", lambda: {"PATH": "/bin"})
    monkeypatch.setattr(writer.subprocess, "run", run)
    monkeypatch.setattr(writer, "TemporaryDirectory", lambda: TemporaryDirectory(dir=tmp_path))

    assert writer.written(ArticleSettings("claude", 4, 30, 7, ()), tmp_path, request).slug == SLUG


@pytest.mark.parametrize("recovers", [True, False])
def test_article_drafting_retries_incomplete_json_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recovers: bool
) -> None:
    answer = json.dumps(
        {
            "title": "Small files, slow uplink",
            "description": "d",
            "tags": ["spark"],
            "cover_alt": "a",
            "cover_prompt": "p",
            "markdown": "## Chain",
            "linkedin": "l",
            "figures": {},
        }
    )
    calls = 0

    async def draft(prompt: str, options: ClaudeAgentOptions, minutes: int) -> str:
        nonlocal calls
        assert (prompt, options.cwd, minutes) == ("Draft", tmp_path, 4)
        calls += 1
        return answer if recovers and calls == 2 else answer[:-1]

    monkeypatch.setattr(writer, "work", draft)
    settings = ArticleSettings("claude", 4, 30, 7, ())
    if recovers:
        assert writer.written(settings, tmp_path, "Draft").slug == SLUG
    else:
        with pytest.raises(json.JSONDecodeError):
            writer.written(settings, tmp_path, "Draft")
    assert calls == 2


def test_article_drafting_propagates_other_claude_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    async def failed(prompt: str, options: ClaudeAgentOptions, minutes: int) -> str:
        raise RuntimeError("writing failed")

    monkeypatch.setattr(writer, "work", failed)
    with pytest.raises(RuntimeError, match="writing failed"):
        writer.written(ArticleSettings("claude", 4, 30, 7, ()), tmp_path, "Draft")


def test_every_written_article_counts_as_covered_so_a_new_draft_picks_another_topic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listed = [
        {"title": "Published", "status": "published"},
        {"title": "Waiting", "status": "draft"},
        {"title": "Turned down", "status": "dismissed"},
    ]
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=listed))
    api = ArticleApi("https://api.example", "key")
    monkeypatch.setattr(api, "client", lambda: httpx.Client(base_url=api.api, transport=transport))

    assert api.titles() == ["Published", "Waiting", "Turned down"]


FIGURE = (
    "<svg xmlns='http://www.w3.org/2000/svg' width='1200' height='675' font-family=\"'Josefin Sans', sans-serif\">"
    "<rect width='1200' height='675' fill='#1d171c'/><text x='60' y='80' fill='#fff0b8'>13.3 min</text></svg>"
)


def test_a_brand_figure_becomes_a_1200_by_675_png_and_a_font_without_fallback_stops_it() -> None:
    png = rendered(FIGURE)

    assert png.startswith(b"\x89PNG") and png[16:24] == (1200).to_bytes(4) + (675).to_bytes(4)
    with pytest.raises(ValueError, match="sans-serif"):
        rendered(FIGURE.replace("'Josefin Sans', sans-serif", "Arial"))


@pytest.mark.parametrize(
    "family",
    [
        "font-family='Josefin Sans'",
        "style=\"font-family: 'Josefin Sans', sans-serif\"",
        "style='font-family:\"Josefin Sans\";fill:#fff'",
    ],
)
def test_a_figure_in_a_bundled_font_or_with_a_css_fallback_renders(family: str) -> None:
    figure = FIGURE.replace("<text ", f"<text {family} ")

    assert rendered(figure).startswith(b"\x89PNG")
    with pytest.raises(ValueError, match="Arial"):
        rendered(figure.replace("Josefin Sans", "Arial").replace("sans-serif", "Arial"))


def test_the_cover_asks_codex_in_the_brand_style_with_the_reference_images_attached(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    prompts = "# Prompts\n\n## Shared style block\n\n> Dark wine velvet, polished brass, glowing mint.\n\n## Images"
    style = style_of(prompts)
    brand = Brand(style, {"agent-lead.png": b"lead", "steam-stage.png": b"stage"})
    seen: list[str] = []

    def run(command: list[str], **_: object) -> subprocess.CompletedProcess[bytes]:
        images = [command[index + 1] for index, part in enumerate(command) if part == "--image"]
        assert [Path(image).read_bytes() for image in images] == [b"lead", b"stage"]
        assert command[-2] == "--"
        seen.append(command[-1])
        return subprocess.CompletedProcess(command, 0, b"", b"")

    monkeypatch.setattr(writer.subprocess, "run", run)
    monkeypatch.setattr(writer.codex, "environment", lambda: {"PATH": "/bin"})
    monkeypatch.setenv(writer.codex.CODEX_HOME, str(tmp_path))
    with pytest.raises(RuntimeError, match="no cover"):
        writer.cover("A robot sorts six golf holes.", brand)

    assert style == "Dark wine velvet, polished brass, glowing mint."
    assert style in seen[0] and "agent-lead.png, steam-stage.png" in seen[0]
    assert "brass robots of the reference images" in seen[0] and "pixel smiles" in seen[0] and "no text" in seen[0]
    assert "Nothing that imitates an existing game, console, character or brand" in seen[0]
    assert "abstract pixel patterns" in seen[0]


def test_article_art_reads_the_published_post_and_links_png_figures() -> None:
    slug = "one-state-became-six"
    post = f"---\ntitle: T\ncoverAlt: A robot sorts six holes.\n---\n\n![States](/blog/{slug}/states.svg)\n"
    files = {f"/src/content/blog/{slug}.md": post, f"/public/blog/{slug}/states.svg": FIGURE}
    transport = httpx.MockTransport(lambda request: httpx.Response(200, text=files[request.url.path]))

    with httpx.Client(base_url="https://raw.example", transport=transport) as client:
        article = published(client, slug)

    assert (article.cover_alt, article.figures) == ("A robot sorts six holes.", {"states.svg": FIGURE})
    assert pngified(article.markdown, slug).endswith(f"![States](/blog/{slug}/states.png)\n")


def test_a_failing_article_run_is_reported_to_bugsink_before_it_exits(monkeypatch: pytest.MonkeyPatch) -> None:
    errors: list[str] = []
    flushed: list[bool] = []
    handler = logger.add(lambda message: errors.append(str(message)), level="ERROR")
    monkeypatch.setattr(articles_main.sentry_sdk, "flush", lambda: flushed.append(True))

    def broken() -> None:
        raise RuntimeError("the lake API is down")

    try:
        with pytest.raises(RuntimeError):
            articles_main.reported("The weekly article", broken)
    finally:
        logger.remove(handler)

    assert "The weekly article failed" in errors[0] and "the lake API is down" in errors[0]
    assert flushed == [True]
