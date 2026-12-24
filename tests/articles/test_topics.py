import json
from pathlib import Path

import httpx
import pytest
import respx
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.articles.topics import (
    FREE_TOPIC,
    SUGGEST_URL,
    TOPICS,
    TOPICS_FILE,
    Topic,
    arms,
    covered,
    record,
    searched_topic,
    suggestions,
    topic_text,
)
from retrospeedlab.articles.writer import prompt

scenarios("features/topics.feature")


class Run:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.demand: dict[str, int] = {}
        self.picked: tuple[Topic, list[str]] | None = None

    def suggest(self, query: str) -> list[str]:
        return [f"{query} {number}" for number in range(self.demand.get(query, 0))]


@pytest.fixture
def run(tmp_path: Path) -> Run:
    return Run(tmp_path / "articles")


@given(parsers.parse('Google suggests {few:d} queries for "{first}" and {many:d} for "{second}"'))
def demand(run: Run, few: int, first: str, many: int, second: str) -> None:
    run.demand = {first: few, second: many}


@given(parsers.parse('"{name}" is covered'))
def is_covered(run: Run, name: str) -> None:
    record(run.folder, name, next(topic for topic in TOPICS if topic.name == name))


@given("every listed topic is covered")
def all_covered(run: Run) -> None:
    for topic in TOPICS:
        record(run.folder, topic.name, topic)


@when(parsers.parse("the article run draws {draw:f}"))
def article_run(run: Run, draw: float) -> None:
    run.picked = searched_topic(run.folder, draw, run.suggest)


@then(parsers.parse('the article is about "{name}"'))
def about(run: Run, name: str) -> None:
    assert run.picked is not None and run.picked[0].name == name


@then("its prompt names the queries people search for")
def names_queries(run: Run) -> None:
    text = topic_text(run.picked)
    assert "make a game with claude code 0; make a game with claude code 1" in text


@given(parsers.parse('the article "{slug}" was drafted on "{name}"'))
def drafted_on(run: Run, slug: str, name: str) -> None:
    record(run.folder, slug, next(topic for topic in TOPICS if topic.name == name))


@given(parsers.parse('the article "{slug}" was drafted on the writer\'s own pick'))
def drafted_own(run: Run, slug: str) -> None:
    record(run.folder, slug, None)


@then(parsers.parse('"{searched}" is a search-topic article and "{own}" an own-topic article'))
def kinds(run: Run, searched: str, own: str) -> None:
    assert arms(run.folder) == {searched: "search", own: "own"}


@then(parsers.parse('"{name}" is covered'))
def then_covered(run: Run, name: str) -> None:
    assert covered(run.folder) == [name]


@then("the article is the writer's own pick")
def own_pick(run: Run) -> None:
    assert run.picked is None and topic_text(run.picked) == FREE_TOPIC


def test_a_recorded_topic_is_kept_next_to_the_earlier_ones(tmp_path: Path) -> None:
    record(tmp_path, "first", TOPICS[0])
    record(tmp_path, "second", TOPICS[1])

    assert covered(tmp_path) == [TOPICS[0].name, TOPICS[1].name]
    assert json.loads((tmp_path / TOPICS_FILE).read_text(encoding="utf-8")) == {
        "first": TOPICS[0].name,
        "second": TOPICS[1].name,
    }


@respx.mock
def test_the_suggestions_are_googles_autocomplete_queries_and_a_failure_stops_the_run() -> None:
    respx.get(SUGGEST_URL).mock(return_value=httpx.Response(200, json=["ai speedrun", ["ai speedrun mario"], []]))
    assert suggestions("ai speedrun") == ["ai speedrun mario"]
    respx.get(SUGGEST_URL).mock(return_value=httpx.Response(503))
    with pytest.raises(httpx.HTTPStatusError):
        suggestions("ai speedrun")


def test_the_weekly_prompt_holds_the_picked_topic_in_place_of_its_placeholder() -> None:
    request = prompt([], "{}", "", 30, topic_text((TOPICS[0], ["ai speedrun mario"])))

    assert f"Write about this topic: {TOPICS[0].name}." in request and "ai speedrun mario" in request
    assert "{" + "topic}" not in request
