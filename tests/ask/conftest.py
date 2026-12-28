import json
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import httpx
import httpx2
import pytest
from agentic_data_analyst import Page, index_docs
from altcha import Challenge, Payload, solve_challenge
from fastapi.testclient import TestClient
from pyarrow import fs
from pytest_bdd import given, parsers, then, when

from retrospeedlab.ask.app import create_app
from retrospeedlab.ask.desk import Desk
from retrospeedlab.ask.feed import StreamFeed
from retrospeedlab.ask.proof import ProofOfWork
from retrospeedlab.ask.snapshot import Snapshot
from tests.ask.claude import MODEL, ScriptedClaude, text

NOW = datetime(2026, 12, 3, 12, tzinfo=UTC)
VISITOR = ("203.0.113.7", 50000)
ALTCHA_KEY = "altcha-test-key"
FEED_KEY = "feed-test-key"
RIVAL = "rival"
SCRIPT = "customElements.define('rsl-oracle', class extends HTMLElement {})"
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


def desk_for(claude: ScriptedClaude, exported: Path, state: Path) -> Desk:
    snapshot = Snapshot(fs.LocalFileSystem(), str(exported), state / "snapshots")
    return Desk(claude.client(), MODEL, snapshot, state, lambda: NOW)


def solved(challenge: Challenge) -> str:
    solution = solve_challenge(challenge)
    assert solution is not None
    return Payload(challenge, solution).to_base64()


def solution_for(client: TestClient) -> str:
    response = client.get("/api/challenge")
    assert response.status_code == 200
    return solved(Challenge.from_dict(response.json()))  # pyright: ignore[reportUnknownMemberType]


def ask(client: TestClient, question: str, style: str) -> httpx2.Response:
    return client.post("/api/ask", json={"question": question, "altcha": solution_for(client), "style": style})


class Stream:
    """The backend's Oracle feed, as the ask app reaches it."""

    def __init__(self) -> None:
        self.heard: list[dict[str, str]] = []
        self.down = False

    def receive(self, request: httpx.Request) -> httpx.Response:
        if self.down:
            return httpx.Response(502)
        assert request.headers["X-API-Key"] == FEED_KEY
        self.heard.append(json.loads(request.content))
        return httpx.Response(204)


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


@pytest.fixture
def desk(claude: ScriptedClaude, exported: Path, state: Path) -> Desk:
    return desk_for(claude, exported, state)


@pytest.fixture
def files(tmp_path: Path) -> Path:
    directory = tmp_path / "files"
    directory.mkdir()
    (directory / "oracle.js").write_text(SCRIPT, encoding="utf-8")
    return directory


@pytest.fixture
def stream() -> Stream:
    return Stream()


@pytest.fixture
def client(desk: Desk, files: Path, stream: Stream) -> TestClient:
    feed = StreamFeed(httpx.AsyncClient(transport=httpx.MockTransport(stream.receive)), FEED_KEY)
    return TestClient(create_app(desk, ProofOfWork(ALTCHA_KEY), feed, files), client=VISITOR)


@pytest.fixture
def replies() -> list[httpx2.Response]:
    return []


@given(parsers.parse('the analyst answers "{reply}" to every question'), target_fixture="claude")
def analyst_answers(reply: str) -> ScriptedClaude:
    return ScriptedClaude([text(reply)])


@given(parsers.parse('a visitor asked "{question}" on the page'))
@when(parsers.parse('a visitor asks "{question}" on the page'))
def visitor_asks(client: TestClient, replies: list[httpx2.Response], question: str) -> None:
    replies.append(ask(client, question, RIVAL))


@given(parsers.parse('a visitor in the "{style}" answer style asked "{question}" on the page'))
@when(parsers.parse('a visitor in the "{style}" answer style asks "{question}" on the page'))
def visitor_asks_in_style(client: TestClient, replies: list[httpx2.Response], style: str, question: str) -> None:
    replies.append(ask(client, question, style))


@when(parsers.parse("a visitor asks a question of {length:d} characters on the page"))
def visitor_asks_long(client: TestClient, replies: list[httpx2.Response], length: int) -> None:
    replies.append(ask(client, "a" * length, RIVAL))


@then(parsers.parse('the reply is "{expected}"'))
def reply_is(replies: list[httpx2.Response], expected: str) -> None:
    assert replies[-1].status_code == 200, replies[-1].text
    assert replies[-1].json()["text"] == expected


@then("the model was not called")
def not_called(claude: ScriptedClaude) -> None:
    assert claude.analyst_calls == 0


@then("the model was called once")
def called_once(claude: ScriptedClaude) -> None:
    assert claude.analyst_calls == 1
