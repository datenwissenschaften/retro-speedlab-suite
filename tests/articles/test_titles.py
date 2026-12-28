import json
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.articles.titles import STYLES, TITLES_FILE, record, title_style
from retrospeedlab.articles.topics import topic_text
from retrospeedlab.articles.writer import prompt

scenarios("features/titles.feature")


class Run:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.views: dict[str, int] = {}
        self.style = ""


@pytest.fixture
def run(tmp_path: Path) -> Run:
    return Run(tmp_path / "articles")


@given(parsers.parse('the article "{slug}" was titled as a "{style}" with {views:d} views'))
def titled_with_views(run: Run, slug: str, style: str, views: int) -> None:
    record(run.folder, slug, style)
    run.views[slug] = views


@given(parsers.parse('the article "{slug}" was titled as a "{style}" without views yet'))
def titled_unmeasured(run: Run, slug: str, style: str) -> None:
    record(run.folder, slug, style)


@when(parsers.parse("the article run draws {draw:f} for its title"))
def article_run(run: Run, draw: float) -> None:
    run.style = title_style(run.folder, draw, run.views)


@then(parsers.parse('the title is a "{style}"'))
def is_style(run: Run, style: str) -> None:
    assert run.style == style


def test_a_recorded_style_is_kept_next_to_the_earlier_ones(tmp_path: Path) -> None:
    record(tmp_path, "first", "statement")
    record(tmp_path, "second", "question")

    assert json.loads((tmp_path / TITLES_FILE).read_text(encoding="utf-8")) == {
        "first": "statement",
        "second": "question",
    }


def test_the_weekly_prompt_holds_the_picked_title_style() -> None:
    request = prompt([], "{}", "", 30, f"{topic_text(None)} {STYLES['question']}")

    assert STYLES["question"] in request
