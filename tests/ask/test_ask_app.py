import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import httpx2
import pytest
from agentic_data_analyst import Page, index_docs
from fastapi.testclient import TestClient
from pyarrow import fs
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.ask.app import create_app, refresh
from retrospeedlab.ask.desk import BUDGET_FILE, Desk
from retrospeedlab.ask.environment import NAMES, ask_environment
from retrospeedlab.ask.snapshot import Snapshot
from tests.ask.claude import MODEL, ScriptedClaude, text, tool_call

scenarios("features/ask_app.feature")

NOW = datetime(2026, 12, 3, 12, tzinfo=UTC)
VISITOR = ("203.0.113.7", 50000)
PAGE = "<!doctype html><title>Ask me anything | RetroSpeedLab</title>"
SNAPSHOT_SQL = """
CREATE TABLE games AS SELECT 'comet_courier' AS slug, 'Pip Express' AS title;
CREATE TABLE runs AS SELECT 'comet_courier' AS game, 301.5 AS record_seconds;
COMMENT ON TABLE games IS 'RetroSpeedLab24''s games.';
COMMENT ON TABLE runs IS 'The AI''s current speedrun of each game.';
"""
SEARCH_PAGE = Page(
    "https://docs.retrospeedlab.com/code/search.html",
    "# Search\n\nThe speedrun search tries inputs from save states.\n\n## Proof\n\nEvery run replays from power-on.",
)


def export(path: Path) -> None:
    path.unlink(missing_ok=True)
    with duckdb.connect(str(path)) as snapshot:
        snapshot.execute(SNAPSHOT_SQL)
    index_docs(path, [SEARCH_PAGE], "porter")


@pytest.fixture
def exported(tmp_path: Path) -> Path:
    bucket = tmp_path / "retro-speedlab-ask"
    bucket.mkdir()
    path = bucket / "retrospeedlab.duckdb"
    export(path)
    return path


@pytest.fixture
def state(tmp_path: Path) -> Path:
    return tmp_path / "state"


@pytest.fixture
def claude() -> ScriptedClaude:
    return ScriptedClaude([text("No answer was scripted.")])


def desk_for(claude: ScriptedClaude, exported: Path, state: Path) -> Desk:
    snapshot = Snapshot(fs.LocalFileSystem(), str(exported), state / "snapshots")
    return Desk(claude.client(), MODEL, snapshot, state, lambda: NOW)


@pytest.fixture
def desk(claude: ScriptedClaude, exported: Path, state: Path) -> Desk:
    return desk_for(claude, exported, state)


@pytest.fixture
def page(tmp_path: Path) -> Path:
    directory = tmp_path / "page"
    directory.mkdir()
    (directory / "index.html").write_text(PAGE, encoding="utf-8")
    return directory


@pytest.fixture
def client(desk: Desk, page: Path) -> TestClient:
    return TestClient(create_app(desk, page), client=VISITOR)


@pytest.fixture
def replies() -> list[httpx2.Response]:
    return []


@given(parsers.parse('the analyst queries "{sql}" and answers "{reply}"'), target_fixture="claude")
def analyst_queries(sql: str, reply: str) -> ScriptedClaude:
    return ScriptedClaude([tool_call("run_sql", {"sql": sql}), text(reply)])


@given(parsers.parse('the analyst searches the docs for "{words}" and answers "{reply}"'), target_fixture="claude")
def analyst_searches(words: str, reply: str) -> ScriptedClaude:
    return ScriptedClaude([tool_call("search_docs", {"query": words}), text(reply)])


@given(parsers.parse('the analyst answers "{reply}" to every question'), target_fixture="claude")
def analyst_answers(reply: str) -> ScriptedClaude:
    return ScriptedClaude([text(reply)])


@given(parsers.parse("today's budget of ${spent:f} is spent"))
def budget_spent(state: Path, spent: float) -> None:
    state.mkdir(parents=True, exist_ok=True)
    (state / BUDGET_FILE).write_text(json.dumps({"day": NOW.date().isoformat(), "spent_usd": spent}), encoding="utf-8")


@given("the lake has not exported a snapshot")
def not_exported(exported: Path) -> None:
    exported.unlink()


def ask(client: TestClient, question: str) -> httpx2.Response:
    return client.post("/api/ask", json={"question": question})


@given(parsers.parse('a visitor asked "{question}" on the page'))
@when(parsers.parse('a visitor asks "{question}" on the page'))
def visitor_asks(client: TestClient, replies: list[httpx2.Response], question: str) -> None:
    replies.append(ask(client, question))


@when(parsers.parse("a visitor asks a question of {length:d} characters on the page"))
def visitor_asks_long(client: TestClient, replies: list[httpx2.Response], length: int) -> None:
    replies.append(ask(client, "a" * length))


@when(parsers.parse("a visitor asks {count:d} different questions on the page"))
def visitor_asks_many(client: TestClient, replies: list[httpx2.Response], count: int) -> None:
    replies.extend(ask(client, f"How many runs were there in month {number}?") for number in range(count))


@when("a visitor opens the page", target_fixture="opened")
def opens_page(client: TestClient) -> httpx2.Response:
    return client.get("/")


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


@then(parsers.parse('the reply is "{expected}"'))
def reply_is(replies: list[httpx2.Response], expected: str) -> None:
    assert reply(replies[-1])["text"] == expected


@then(parsers.parse('the reply shows the query with the row "{row}"'))
def shows_query(replies: list[httpx2.Response], row: str) -> None:
    [query] = reply(replies[-1])["queries"]
    assert query["sql"].startswith("SELECT g.title")
    assert [str(value) for value in query["rows"][0]] == row.split(", ")


@then(parsers.parse('the reply cites the page "{title}" at "{url}" once'))
def cites_page(replies: list[httpx2.Response], title: str, url: str) -> None:
    assert reply(replies[-1])["pages"] == [{"title": title, "url": url}]


@then(parsers.parse('the page says "{words}"'))
def page_says(opened: httpx2.Response, words: str) -> None:
    assert opened.status_code == 200
    assert words in opened.text


@then("the last reply asks to try again in some minutes")
def try_again(replies: list[httpx2.Response]) -> None:
    last = reply(replies[-1])
    assert last["outcome"] == "rate_limited"
    assert "try again in" in last["text"]


@then("the model was not called")
def not_called(claude: ScriptedClaude) -> None:
    assert claude.analyst_calls == 0


@then("the model was called once")
def called_once(claude: ScriptedClaude) -> None:
    assert claude.analyst_calls == 1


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
