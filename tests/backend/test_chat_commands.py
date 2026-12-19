import asyncio
import json
from datetime import UTC, date, datetime

import httpx
import pytest
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter

from retrospeedlab.backend.chat_commands import ideas as ideas_module
from retrospeedlab.backend.chat_commands import router as chat
from retrospeedlab.backend.chat_commands.game_lines import (
    COMMANDS,
    leaderboard_line,
    named_game,
    now_line,
    record_line,
    vs_line,
)
from retrospeedlab.backend.chat_commands.ideas import send_idea
from retrospeedlab.backend.chat_commands.lines import clock, how_line, lab_line, stats_line
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.highscores.model import Board, BoardEntry
from retrospeedlab.backend.lab_runs.model import LabRun
from retrospeedlab.backend.live.speedrun import Speedrun
from retrospeedlab.backend.main import app
from retrospeedlab.backend.predictions.router import MODERATORS_ONLY, predict_router
from retrospeedlab.backend.tech_stack.model import CollectionGame

from .moments import IDLE, speedrun_metadata

LINK = "https://www.retrospeedlab.com/progress?utm_source=twitch&utm_campaign=command&utm_content=leaderboard"
DISCORD = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
STUCK = {"state": "Bridge2", "since": "2026-11-04T10:00:00Z", "searches": 3}


def lab_run(outcome: str) -> LabRun:
    return LabRun(game="game", stamp="2026-11-04T1000", outcome=outcome, minutes=9.4, subagents=4)


def test_stats_count_the_cleared_levels_and_say_where_the_search_is_stuck() -> None:
    run = Speedrun.model_validate(speedrun_metadata(4, 307.1, STUCK, IDLE)["speedrun"])
    line = stats_line(run, LINK)
    assert line.startswith("1 of 2 levels cleared · proven run 5:07.10 · stuck in Bridge 2 after 3 tries")
    assert line.endswith(f"{LINK}")


def test_lab_line_reports_the_ship_rate_and_the_last_headline() -> None:
    runs = [lab_run("deployed"), lab_run("notes"), lab_run("notes"), lab_run("rejected")]
    line = lab_line(runs, "Level 2 ledge mapped", LINK)
    assert line.startswith("4 lab runs so far, 25% shipped code. Last run: Level 2 ledge mapped (9 min, 4 subagent")
    assert lab_line([lab_run("notes")], None, LINK).startswith("1 lab runs so far, 0% shipped code. Last run: it added")


def test_lines_fit_a_twitch_message() -> None:
    assert len(how_line("Pixel Pilgrim", LINK)) <= 500
    assert lab_line([], None, LINK) == f"No lab run on this game yet. {LINK}"
    assert clock(62.5) == "1:02.50"


NOW = datetime(2026, 11, 25, 20, 0, tzinfo=UTC)
PILGRIM = CollectionGame(
    number=1,
    slug="pixel-pilgrim",
    title="Pixel Pilgrim",
    version="1.0.0",
    released=date(2026, 11, 14),
    genre="Platformer",
    pitch="A pilgrim.",
)


def speedrun(history: list[tuple[str, float]], won: bool) -> Speedrun:
    reported = speedrun_metadata(4, history[-1][1], None, IDLE)["speedrun"]
    reported["history"] = [{"at": at, "seconds": seconds} for at, seconds in history]
    reported["won"] = won
    return Speedrun.model_validate(reported)


def board(entries: list[BoardEntry]) -> Board:
    return Board(
        game="pixel-pilgrim",
        title="Pixel Pilgrim",
        version="1.0.0",
        released=date(2026, 11, 14),
        frame_rate=60.0,
        humans=sum(not entry.ai for entry in entries),
        entries=entries,
        ai_splits=[],
        plays=None,
        itch_plays=None,
    )


def entry(place: int, name: str, ai: bool, seconds: float) -> BoardEntry:
    return BoardEntry(place=place, name=name, ai=ai, frames=round(seconds * 60), seconds=seconds)


def test_now_names_the_game_the_level_and_the_frames_saved_today() -> None:
    run = speedrun([("2026-11-24T10:00:00+00:00", 300.0), ("2026-11-25T09:00:00+00:00", 298.5)], True)
    line = now_line(run, NOW, LINK)
    assert line == f"Pixel Pilgrim: the search is on Level 2 (Bridge 2). 90 frames saved today. {LINK}"


def test_record_says_when_the_run_last_improved() -> None:
    run = speedrun([("2026-11-25T17:00:00+00:00", 298.5)], True)
    assert (
        record_line(PILGRIM, run, NOW, LINK)
        == f"Pixel Pilgrim record: 4:58.50 from power-on, last improved 3 h ago. {LINK}"
    )
    unfinished = record_line(PILGRIM, speedrun([("2026-11-20T17:00:00+00:00", 70.0)], False), NOW, LINK)
    assert unfinished.startswith(
        "Pixel Pilgrim: no finish yet, the proven run clears 1 of 2 levels, last improved 5 days ago"
    )
    assert record_line(PILGRIM, None, NOW, LINK).startswith("The AI has no proven run on Pixel Pilgrim yet.")


def test_vs_puts_the_best_human_against_the_ai_with_the_link_to_play() -> None:
    play = "https://games.retrospeedlab.com/pixel-pilgrim/"
    line = vs_line(board([entry(1, "the AI", True, 290.0), entry(2, "ada", False, 301.5)]), play)
    assert line == f"Pixel Pilgrim: best human ada 5:01.50 vs the AI 4:50.00, the AI leads by 11.50 s. Play it: {play}"
    assert vs_line(board([]), play).startswith("Pixel Pilgrim: no human has finished it yet, the AI has not finished")


def test_leaderboard_lists_the_top_places_within_a_twitch_message() -> None:
    places = [entry(place, f"runner{place}", place == 1, 280.0 + place) for place in range(1, 12)]
    line = leaderboard_line(board(places), LINK)
    assert line.startswith("Pixel Pilgrim top: 1. the AI 4:41.00 · 2. runner2 4:42.00")
    assert "runner6" not in line
    assert len(line) <= 500
    assert len(COMMANDS) <= 400


def test_a_game_is_found_by_its_title_or_slug() -> None:
    assert named_game("pixel pilgrim", [PILGRIM]) == PILGRIM
    assert named_game("Pixel-Pilgrim", [PILGRIM]) == PILGRIM
    assert named_game("tetris", [PILGRIM]) is None


@respx.mock
def test_ideas_reach_discord_once_per_viewer_every_ten_minutes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ideas_module, "limiter", MovingWindowRateLimiter(MemoryStorage()))
    posted = respx.post(f"{DISCORD_API}/channels/ideas/messages").mock(return_value=httpx.Response(200, json={}))
    first = asyncio.run(send_idea(DISCORD, "viewer", " a race mode ", "https://www.twitch.tv/retrospeedlab"))
    again = asyncio.run(send_idea(DISCORD, "Viewer", "another one", "https://www.twitch.tv/retrospeedlab"))

    assert first == "@viewer thanks, your idea is with the owner on Discord."
    assert again == "@Viewer one idea every 10 minutes, please."
    assert posted.call_count == 1
    body = json.loads(posted.calls.last.request.content)
    assert body["embeds"][0]["description"] == "a race mode"
    assert body["allowed_mentions"] == {"parse": []}


def test_now_says_the_search_is_paused_when_the_run_has_not_reported_for_a_while() -> None:
    run = speedrun([("2026-11-24T10:00:00+00:00", 300.0)], True)
    run.updated_at = datetime(2026, 11, 20, 20, 0, tzinfo=UTC)
    line = now_line(run, NOW, LINK)
    assert line == f"Pixel Pilgrim: the search is paused, last on Level 2 (Bridge 2) 5 days ago. {LINK}"


def test_now_names_a_state_only_when_it_is_not_the_level() -> None:
    run = speedrun([("2026-11-24T10:00:00+00:00", 300.0)], True)
    run.levels[1].name = "Bridge 2"
    assert now_line(run, NOW, LINK).startswith("Pixel Pilgrim: the search is on Bridge 2. 0 frames saved today.")


class Desk:
    def __init__(self) -> None:
        self.started: list[datetime] = []

    async def start(self, now: datetime) -> str:
        self.started.append(now)
        return "Prediction open"


def test_only_streamelements_with_the_chat_key_gets_an_answer() -> None:
    client = TestClient(app)
    assert client.get("/chat/help").status_code == 422
    assert client.get("/chat/help", params={"key": "guess"}).status_code == 401
    assert client.get("/chat/help", params={"key": "chät"}).status_code == 401
    assert client.get("/chat/help", params={"key": "chat-key"}).text == COMMANDS


@respx.mock
def test_an_idea_without_the_chat_key_never_reaches_discord() -> None:
    posted = respx.post(f"{DISCORD_API}/channels/ideas/messages").mock(return_value=httpx.Response(200, json={}))
    response = TestClient(app).get("/chat/idea", params={"user": "viewer", "text": "spam", "key": "guess"})
    assert response.status_code == 401
    assert not posted.called


def test_only_the_broadcaster_and_moderators_start_a_prediction() -> None:
    desk = Desk()
    predictions = FastAPI()
    predictions.include_router(predict_router(desk))  # type: ignore[arg-type]
    client = TestClient(predictions)

    assert client.get("/chat/predict", params={"level": 1500}).status_code == 422
    assert client.get("/chat/predict", params={"level": 1500, "key": "guess"}).status_code == 401
    assert client.get("/chat/predict", params={"level": 400, "key": "chat-key"}).text == MODERATORS_ONLY
    assert not desk.started
    assert client.get("/chat/predict", params={"level": 500, "key": "chat-key"}).text == "Prediction open"
    assert client.get("/chat/predict", params={"level": 1500, "key": "chat-key"}).text == "Prediction open"
    assert len(desk.started) == 2


def test_a_record_command_reads_the_lake_off_the_event_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    on_event_loop: list[bool] = []

    def runs() -> dict:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            on_event_loop.append(False)
        else:
            on_event_loop.append(True)
        return {}

    monkeypatch.setattr(chat, "game_runs", runs)
    response = TestClient(app).get("/chat/record", params={"game": "comet courier", "key": "chat-key"})

    assert response.status_code == 200
    assert on_event_loop == [False]
