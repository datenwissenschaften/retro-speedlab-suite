import asyncio
import json
from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from retrospeedlab.backend.config import DATABASE_URL
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.lab_runs import announce, insight, router
from retrospeedlab.backend.lab_runs.announce import report_of
from retrospeedlab.backend.lab_runs.insight import release_facts
from retrospeedlab.backend.lab_runs.model import LabRun, find
from retrospeedlab.backend.lab_runs.progress import measure_progress
from retrospeedlab.backend.lakehouse.live import PolicyPulse
from retrospeedlab.backend.live.speedrun import Game, HistoryPoint
from retrospeedlab.backend.main import app
from retrospeedlab.backend.narration.openrouter import COMPLETIONS_URL
from retrospeedlab.backend.reports.model import Report
from retrospeedlab.backend.tech_stack.model import CollectionGame

UPLOAD = {"X-API-Key": "upload-key"}
GAME = "pixel-pilgrim"
LIVE = Game(id=GAME, title="Pixel Pilgrim", version="1.0.0", collection="RetroSpeedLab24", category="Any%")
TIMELINE = {
    "lanes": ["lead", "scout"],
    "blocks": [{"lane": 1, "start": 2.0, "end": 9.5, "name": "Bash", "failed": False}],
    "handoffs": [{"at": 1.5, "source": 0, "target": 1}],
}
RUN = {
    "outcome": "deployed",
    "cost_usd": 1.98,
    "minutes": 9.0,
    "turns": 68,
    "subagents": 4,
    "commits": 6,
    "tool_errors": 1,
    "timeline": TIMELINE,
}

OPENROUTER = {"api_key": "key", "model": "anthropic/claude-haiku-5.5"}
INSIGHT = "The team works in short runs.\nMost of its work ships as notes.\nRecent runs ship code more often."

DISCORD = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
HEADLINE = "The team found why Level 8 stops the search"
REPORT_LINES = ["The jump at the Level 8 gap fails in 9 of 12 tries.", "The search now tries the jump earlier."]
POST = (
    "The lab team spent 9 minutes on Level 8, where the jump at the gap fails in 9 of 12 tries. "
    "It changed the search to try the jump earlier, and that change passed every check and now runs."
)

client = TestClient(app)


def completed(text: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": text}}]})


def known_as(monkeypatch: pytest.MonkeyPatch, slug: str) -> None:
    known = CollectionGame(
        number=9, slug=slug, title=slug, version="1.0.0", released=date(2026, 11, 14), genre="Puzzle", pitch="."
    )

    async def known_game(name: str) -> CollectionGame:
        return known

    monkeypatch.setattr(router, "known_game", known_game)


def lab_posts(route: respx.Route) -> list[dict]:
    return [json.loads(call.request.content)["embeds"][0] for call in route.calls]


@pytest.fixture(autouse=True)
def tables(monkeypatch: pytest.MonkeyPatch) -> None:
    Base.metadata.create_all(engine)
    monkeypatch.setattr(router, "OPENROUTER", OPENROUTER)
    monkeypatch.setattr(router, "live_game", lambda: GAME)
    monkeypatch.setattr(router, "live_run_game", lambda: LIVE)
    monkeypatch.setattr(router, "game_policy", lambda game: None)
    insight.cache.clear()
    insight.failures.clear()


def test_a_lab_run_is_listed_without_its_timeline_and_read_with_it() -> None:
    assert client.put(f"/lab-runs/{GAME}/2026-11-04T1000", json=RUN, headers=UPLOAD).status_code == 204
    assert (
        client.put(f"/lab-runs/{GAME}/2026-11-04T1000", json={**RUN, "commits": 7}, headers=UPLOAD).status_code == 204
    )

    listed = [run for run in client.get("/lab-runs").json() if run["stamp"] == "2026-11-04T1000"]
    read = client.get(f"/lab-runs/{GAME}/2026-11-04T1000").json()

    assert len(listed) == 1 and listed[0]["commits"] == 7 and "timeline" not in listed[0]
    assert read["timeline"] == TIMELINE


def test_a_lab_run_needs_the_upload_key_and_a_known_outcome() -> None:
    assert client.put(f"/lab-runs/{GAME}/stamp", json=RUN, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.put(f"/lab-runs/{GAME}/stamp", json={**RUN, "outcome": "won"}, headers=UPLOAD).status_code == 422
    assert client.get(f"/lab-runs/{GAME}/missing").status_code == 404


def test_progress_is_measured_from_the_end_of_a_run_to_the_start_of_the_next(monkeypatch: pytest.MonkeyPatch) -> None:
    game = "progress-game"
    known_as(monkeypatch, game)
    monkeypatch.setattr(router, "live_run_game", lambda: LIVE.model_copy(update={"id": game}))
    history = [
        HistoryPoint(at=datetime(2026, 11, 1, 9, 0, tzinfo=UTC), seconds=100.0),
        HistoryPoint(at=datetime(2026, 11, 1, 12, 0, tzinfo=UTC), seconds=130.0),
        HistoryPoint(at=datetime(2026, 11, 1, 13, 0, tzinfo=UTC), seconds=128.5),
    ]
    for stamp in ("2026-11-01T1000", "2026-11-01T1400", "2026-11-01T1600", "2026-11-01T1800"):
        client.put(f"/lab-runs/{game}/{stamp}", json={**RUN, "minutes": 30.0}, headers=UPLOAD)
    with Session(engine) as session:
        latest = find(session, game, "2026-11-01T1800")
        assert latest is not None
        measure_progress(session, latest, history)

    progress = {run["stamp"]: run["progress"] for run in client.get("/lab-runs").json() if run["game"] == game}

    assert progress["2026-11-01T1000"] == {"progressed": True, "hours": 1.5, "seconds": 28.5}
    assert progress["2026-11-01T1400"] == {"progressed": False, "hours": None, "seconds": 0.0}
    assert progress["2026-11-01T1800"] is None


@respx.mock
def test_the_insight_is_written_once_per_new_lab_run() -> None:
    written = httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": INSIGHT}}]})
    completion = respx.post(COMPLETIONS_URL).mock(return_value=written)
    client.put(f"/lab-runs/{GAME}/2026-11-04T1100", json=RUN, headers=UPLOAD)

    first, second = client.get("/lab-runs/insight").json(), client.get("/lab-runs/insight").json()

    assert first == second and first["lines"] == INSIGHT.splitlines()
    assert completion.call_count == 1
    assert "Lab runs so far" in completion.calls[0].request.content.decode()


@pytest.mark.parametrize("path", ["/lab-runs/insight", f"/games/{GAME}/lab-runs/insight"])
@respx.mock
def test_insight_releases_the_database_connection_before_external_reads(
    path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def policy(game: str | None) -> None:
        assert engine.pool.checkedout() == 0

    def completion(request: httpx.Request) -> httpx.Response:
        assert engine.pool.checkedout() == 0
        return completed(INSIGHT)

    monkeypatch.setattr(router, "game_policy", policy)
    respx.post(COMPLETIONS_URL).mock(side_effect=completion)
    assert client.put(f"/lab-runs/{GAME}/2026-11-04T1200", json=RUN, headers=UPLOAD).status_code == 204

    response = client.get(path)

    assert response.status_code == 200
    assert response.json()["lines"] == INSIGHT.splitlines()


def test_the_newest_policy_round_becomes_an_insight_fact() -> None:
    at = datetime(2026, 11, 21, 18, 0, tzinfo=UTC)
    pulse = PolicyPulse(
        game=GAME,
        run="3f2a",
        round=12,
        reward=2.54,
        loss=None,
        entropy=None,
        exit_rate=0.1,
        rounds_last_hour=9,
        reward_mean_last_hour=1.0,
        last_event_at=at,
        updated_at=at,
    )

    assert release_facts(pulse) == [
        "The newest PPO training run of the policy is at round 12 with a reward of 2.5 per episode, "
        "after 9 rounds in the last hour."
    ]
    assert release_facts(None) == []


def test_a_report_belongs_to_the_lab_run_it_was_written_in() -> None:
    run = LabRun(stamp="2026-11-05T1000", minutes=30.0)
    stamps = ("2026-11-05T0957", "2026-11-05T1001", "2026-11-05T1100")
    early, inside, later = (Report(name=f"{stamp}.md") for stamp in stamps)

    assert report_of(run, [later, early, inside]) is inside
    assert report_of(run, [later]) is None


@respx.mock
def test_a_finished_lab_run_is_posted_in_the_model_s_words_from_its_report(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(router, "DISCORD", DISCORD)
    known_as(monkeypatch, "posted-game")
    completion = respx.post(COMPLETIONS_URL).mock(return_value=completed(POST))
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))
    with Session(engine) as session:
        session.add(Report(game="posted-game", name="2026-11-05T0601.md", headline=HEADLINE, lines=REPORT_LINES))
        session.commit()

    client.put("/lab-runs/posted-game/2026-11-05T0600", json=RUN, headers=UPLOAD)

    assert [(post["title"], post["description"]) for post in lab_posts(posted)] == [
        ("🧪 The lab opened a pull request", POST)
    ]
    assert HEADLINE in completion.calls[0].request.content.decode()


@respx.mock
def test_a_lab_run_post_the_model_gets_wrong_keeps_the_fixed_text(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(router, "DISCORD", DISCORD)
    monkeypatch.setattr(announce, "REPORT_WAIT", timedelta(0))
    known_as(monkeypatch, "unreported-game")
    respx.post(COMPLETIONS_URL).mock(return_value=completed("The team worked 45 minutes and made 3 commits."))
    posted = respx.post(f"{DISCORD_API}/channels/lab/messages").mock(return_value=httpx.Response(200))

    client.put("/lab-runs/unreported-game/2026-11-05T0600", json={**RUN, "outcome": "notes"}, headers=UPLOAD)

    assert [post["description"] for post in lab_posts(posted)] == [
        "Claude Code worked 9 min, handed out 4 subagent tasks and made 6 commits. "
        "It saved its findings to the notes for the next run."
    ]


async def posted_while_the_pool_is_full(game: str, stamp: str) -> str:
    held = announce.engine.connect()
    asyncio.get_running_loop().call_later(0.2, held.close)
    return (await announce.reported_post(DISCORD, game, stamp, "")).announcement.title


def test_the_lab_post_waits_for_a_free_connection_without_stopping_the_server(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(announce, "engine", create_engine(DATABASE_URL, pool_size=1, max_overflow=0, pool_timeout=2))
    with Session(engine) as session:
        session.add(LabRun(game="waiting-game", major=1, stamp="2026-11-05T0600", **RUN))
        session.add(Report(game="waiting-game", name="2026-11-05T0601.md", headline=HEADLINE, lines=REPORT_LINES))
        session.commit()

    title = asyncio.run(posted_while_the_pool_is_full("waiting-game", "2026-11-05T0600"))

    assert title == "🧪 The lab opened a pull request"


def lab_runs() -> list[LabRun]:
    return [LabRun(game=GAME, major=1, stamp="2026-11-04T1300", **RUN)]


def test_concurrent_misses_write_one_insight_and_a_failure_is_kept_for_five_minutes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    written: list[str] = []

    async def write(openrouter: dict[str, str], runs: list[LabRun], policy: PolicyPulse | None) -> insight.Insight:
        written.append(runs[0].stamp)
        await asyncio.sleep(0.01)
        if len(runs) > 1:
            raise httpx.ConnectError("OpenRouter is down")
        return insight.Insight(runs=len(runs), lines=["One line."])

    async def both() -> list[insight.Insight]:
        return list(await asyncio.gather(*(insight.insight(OPENROUTER, lab_runs(), None) for _ in range(2))))

    monkeypatch.setattr(insight, "write_insight", write)
    first, second = asyncio.run(both())
    broken = [*lab_runs(), *lab_runs()]
    for _ in range(2):
        with pytest.raises(httpx.ConnectError):
            asyncio.run(insight.insight(OPENROUTER, broken, None))

    assert first == second and len(written) == 2
    assert insight.failures.ttl == 5 * 60
