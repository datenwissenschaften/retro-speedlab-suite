import asyncio
import json
from http import HTTPStatus
from pathlib import Path
from typing import Any

import httpx2
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.ask.app import refresh
from retrospeedlab.ask.desk import BUDGET_FILE, Desk
from retrospeedlab.ask.domain import STYLES
from retrospeedlab.ask.environment import NAMES, ask_environment
from retrospeedlab.experiments import EXPERIMENTS
from tests.ask.claude import ScriptedClaude, text, tool_call
from tests.ask.conftest import NOW, RIVAL, SCRIPT, ask, desk_for, export

scenarios("features/ask_app.feature")


@given(parsers.parse('the analyst queries "{sql}" and answers "{reply}"'), target_fixture="claude")
def analyst_queries(sql: str, reply: str) -> ScriptedClaude:
    return ScriptedClaude([tool_call("run_sql", {"sql": sql}), text(reply)])


@given(parsers.parse('the analyst searches the docs for "{words}" and answers "{reply}"'), target_fixture="claude")
def analyst_searches(words: str, reply: str) -> ScriptedClaude:
    return ScriptedClaude([tool_call("search_docs", {"query": words}), text(reply)])


@given(parsers.parse("today's budget of ${spent:f} is spent"))
def budget_spent(state: Path, spent: float) -> None:
    state.mkdir(parents=True, exist_ok=True)
    (state / BUDGET_FILE).write_text(json.dumps({"day": NOW.date().isoformat(), "spent_usd": spent}), encoding="utf-8")


@given("the lake has not exported a snapshot")
def not_exported(exported: Path) -> None:
    exported.unlink()


@when(parsers.parse("a visitor asks {count:d} different questions on the page"))
def visitor_asks_many(client: TestClient, replies: list[httpx2.Response], count: int) -> None:
    replies.extend(ask(client, f"How many runs were there in month {number}?", RIVAL) for number in range(count))


@when("a visitor opens the ask app's address", target_fixture="opened")
def opens_address(client: TestClient) -> httpx2.Response:
    return client.get("/", follow_redirects=False)


@when(parsers.parse('the website loads "{path}" from the ask app'), target_fixture="opened")
def loads_file(client: TestClient, path: str) -> httpx2.Response:
    return client.get(path)


@when("the lake exports a new snapshot")
def exports_again(exported: Path) -> None:
    export(exported)


@when("the app looks for a new snapshot")
def looks_for_snapshot(desk: Desk) -> None:
    asyncio.run(refresh(desk))


@when("the app starts", target_fixture="startup")
def app_starts(claude: ScriptedClaude, exported: Path, state: Path) -> Exception | Desk:
    try:
        return desk_for(claude, exported, state)
    except FileNotFoundError as error:
        return error


@when(parsers.parse("the app reads an environment without {name}"), target_fixture="startup")
def reads_environment(name: str) -> Exception | Any:
    environment = {variable: "set" for variable in NAMES.values() if variable != name}
    try:
        return ask_environment(environment)
    except RuntimeError as error:
        return error


def reply(response: httpx2.Response) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    return response.json()


@then("the reply shows no query")
def shows_no_query(replies: list[httpx2.Response]) -> None:
    assert set(reply(replies[-1])) == {"text", "outcome", "pages", "games"}


@then(parsers.parse('the reply cites the page "{title}" at "{url}" once'))
def cites_page(replies: list[httpx2.Response], title: str, url: str) -> None:
    assert reply(replies[-1])["pages"] == [{"title": title, "url": url}]


def game_shown(replies: list[httpx2.Response], title: str) -> dict[str, Any]:
    return next(game for game in reply(replies[-1])["games"] if game["title"] == title)


@then(parsers.parse('the reply shows "{title}" with my record of {seconds:f} seconds'))
def shows_record(replies: list[httpx2.Response], title: str, seconds: float) -> None:
    assert game_shown(replies, title) == {"slug": "comet_courier", "title": title, "record_seconds": seconds}


@then(parsers.parse('the reply shows the games "{titles}"'))
def shows_games(replies: list[httpx2.Response], titles: str) -> None:
    assert [game["title"] for game in reply(replies[-1])["games"]] == titles.split(", ")


@then(parsers.parse('the reply shows "{title}" without a record'))
def shows_no_record(replies: list[httpx2.Response], title: str) -> None:
    assert game_shown(replies, title)["record_seconds"] is None


@when("the jar asks for its starter questions", target_fixture="starters")
def asks_starters(client: TestClient) -> dict[str, Any]:
    response = client.get("/api/starters")
    assert response.status_code == HTTPStatus.OK
    return response.json()


@then(parsers.parse('today\'s daily is "{title}"'))
def daily_is(starters: dict[str, Any], title: str) -> None:
    assert starters["daily"] == title


@then(parsers.parse("the starters name all {count:d} of my games"))
def names_games(starters: dict[str, Any], count: int) -> None:
    assert len(set(starters["titles"])) == count


@then(parsers.parse('they are sent to "{url}"'))
def sent_to(opened: httpx2.Response, url: str) -> None:
    assert opened.status_code == HTTPStatus.PERMANENT_REDIRECT
    assert opened.headers["location"] == url


@then("the script arrives")
def script_arrives(opened: httpx2.Response) -> None:
    assert opened.status_code == HTTPStatus.OK
    assert opened.text == SCRIPT


@then("the last reply asks to try again in some minutes")
def try_again(replies: list[httpx2.Response]) -> None:
    last = reply(replies[-1])
    assert last["outcome"] == "rate_limited"
    assert "try again in" in last["text"]


@then("the model was called twice")
def called_twice(claude: ScriptedClaude) -> None:
    assert claude.analyst_calls == 2


@then("it refuses to start because the snapshot is missing")
def refuses_without_snapshot(startup: Exception | Desk) -> None:
    assert isinstance(startup, FileNotFoundError)


@then(parsers.parse("it refuses to start and names {name}"))
def refuses_without_secret(startup: Exception | Any, name: str) -> None:
    assert isinstance(startup, RuntimeError)
    assert name in str(startup)


@then(parsers.parse('the analyst was told to end on "{ending}"'))
def told_to_end_on(claude: ScriptedClaude, ending: str) -> None:
    assert ending in claude.systems[-1]
    assert all(rule not in claude.systems[-1] for rule in STYLES.values() if ending not in rule)


@then("the reply is refused")
def refused(replies: list[httpx2.Response]) -> None:
    assert replies[-1].status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_the_ask_app_answers_in_exactly_the_answer_style_tests_variants() -> None:
    assert tuple(STYLES) == EXPERIMENTS["answer_style"].variants
