from fnmatch import fnmatch
from pathlib import Path

import msgspec
import yaml
from pytest_bdd import given, scenarios, then

scenarios("features/docs_index.feature")

DOCS = Path(__file__).parents[2] / "docs-site"
HOME = "index.md"
LLMS_PLUGIN = "llmstxt"
SHORTEST, LONGEST = 110, 160
FRONT_MATTER = "---\n"


class LlmsTxt(msgspec.Struct):
    sections: dict[str, list[str]]


class DocsConfig(msgspec.Struct):
    nav: list[dict[str, object]]
    plugins: list[str | dict[str, object]]


class FrontMatter(msgspec.Struct):
    description: str


def nav_pages(entries: list[dict[str, object]]) -> list[str]:
    pages: list[str] = []
    for entry in entries:
        for value in entry.values():
            if isinstance(value, list):
                pages += nav_pages(msgspec.convert(value, list[dict[str, object]]))
            elif isinstance(value, str) and value.endswith(".md"):
                pages.append(value)
    return pages


def llms_patterns(config: DocsConfig) -> list[str]:
    plugin = next(entry for entry in config.plugins if isinstance(entry, dict) and LLMS_PLUGIN in entry)
    llms = msgspec.convert(plugin[LLMS_PLUGIN], LlmsTxt)
    return [pattern for entries in llms.sections.values() for pattern in entries]


def description(page: str) -> str:
    text = (DOCS / "pages" / page).read_text(encoding="utf-8")
    assert text.startswith(FRONT_MATTER), f"{page} has no front matter"
    return msgspec.convert(yaml.safe_load(text.split(FRONT_MATTER)[1]), FrontMatter).description


@given("the docs configuration", target_fixture="config")
def docs_config() -> DocsConfig:
    return msgspec.convert(yaml.safe_load((DOCS / "mkdocs.yml").read_text(encoding="utf-8")), DocsConfig)


@then("every page in the navigation except the home page is in an llms.txt section")
def listed(config: DocsConfig) -> None:
    patterns = llms_patterns(config)
    pages = [page for page in nav_pages(config.nav) if page != HOME]
    assert [page for page in pages if not any(fnmatch(page, pattern) for pattern in patterns)] == []


@then("every page in the navigation has a description of 110 to 160 characters")
def described(config: DocsConfig) -> None:
    lengths = {page: len(description(page)) for page in nav_pages(config.nav)}
    assert {page: length for page, length in lengths.items() if not SHORTEST <= length <= LONGEST} == {}
