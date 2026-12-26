import asyncio
import gzip
import hashlib
import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import Session

from retrospeedlab.backend import database
from retrospeedlab.backend.config import DATABASE_URL
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.games import collection as collection_module
from retrospeedlab.backend.games import videos as videos_module
from retrospeedlab.backend.games.runs import GameRun
from retrospeedlab.backend.lakehouse.outbox import LAB_REPORTS, publish
from retrospeedlab.backend.lakehouse.payloads import report_key, report_payload
from retrospeedlab.backend.live import router as live_router
from retrospeedlab.backend.live import video as video_module
from retrospeedlab.backend.main import app
from retrospeedlab.backend.reports.model import Report
from retrospeedlab.backend.rotation import router as rotation
from retrospeedlab.backend.rotation.model import PublishedSchedule, Schedule, ScheduledTurn
from retrospeedlab.backend.tech_stack.collection import CollectionFile

from .lake import stream_outbox
from .moments import IDLE, speedrun_metadata

UPLOAD = {"X-API-Key": "upload-key"}
MP4 = {"Content-Type": "video/mp4"}
TURN = timedelta(hours=1)
VIDEO_UPLOAD = {**UPLOAD, **MP4}
MOVIE = b"\x00\x00\x00\x20ftypisom" + bytes(range(256)) * 4
COLLECTION = """title: RetroSpeedLab24
games:
  - number: 2
    slug: blinkwisp
    title: Blinkwisp
    version: 1.0.0
    released: 2026-11-14
    genre: Top-down action puzzle
    pitch: A lamplighter who throws her wisp of light and blinks to wherever it is.
  - number: 1
    slug: comet_courier
    title: Comet Courier
    version: 1.0.0
    released: 2026-11-14
    genre: Momentum platformer
    pitch: A rooftop courier whose comet tail heats up with speed.
  - number: 3
    slug: zenith_rush
    title: Zenith Rush
    version: 1.0.0
    released: 2026-11-16
    genre: Vertical shooter
    pitch: A swift whose weak gun is backed by a parry ring.
"""
LAB_RUN = {
    "outcome": "notes",
    "cost_usd": 1.0,
    "minutes": 9.0,
    "turns": 10,
    "subagents": 1,
    "commits": 0,
    "tool_errors": 0,
    "timeline": {"lanes": ["lead"], "blocks": [], "handoffs": []},
}

client = TestClient(app)


def published(text: str) -> None:
    collection = CollectionFile.model_validate(yaml.safe_load(text))
    collection_module.COLLECTION = CollectionFile(
        title=collection.title, games=sorted(collection.games, key=lambda game: game.number)
    )


@pytest.fixture(autouse=True)
def collection() -> None:
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(delete(GameRun))
        session.commit()
    published(COLLECTION)
    turn_of(["comet_courier", "blinkwisp", "zenith_rush"])


def turn_of(games: list[str]) -> None:
    now = datetime.now(UTC)
    turn = ScheduledTurn(starts_at=now - TURN, ends_at=now + TURN, best_runs=False, games=games)
    rotation.store.published = PublishedSchedule(published_at=now, schedule=Schedule(turns=[turn]))


def version(video: bytes) -> str:
    return hashlib.sha256(video).hexdigest()[:12]


SPRITES = [{"signature": "comet", "name": "Comet orb", "png": "iVBORw0KGgo="}]


def snapshot(game: str, seconds: float, updated_at: datetime) -> bytes:
    metadata = speedrun_metadata(3, seconds, None, IDLE)
    metadata["speedrun"]["game"]["id"] = game
    metadata["speedrun"]["updated_at"] = updated_at.isoformat()
    metadata["speedrun"]["sprites"] = SPRITES
    return gzip.compress(json.dumps({"metadata": metadata}).encode())


def report_run(game: str, seconds: float, updated_at: datetime) -> None:
    assert client.put("/live/snapshot", content=snapshot(game, seconds, updated_at), headers=UPLOAD).status_code == 204


def test_every_game_is_listed_in_order_with_its_last_run() -> None:
    report_run("comet_courier", 74.76, datetime.now(UTC))

    games = client.get("/games").json()

    assert [game["slug"] for game in games] == ["comet_courier", "blinkwisp", "zenith_rush"]
    assert games[0]["run"] == {
        "won": False,
        "seconds": 74.76,
        "levels_cleared": 1,
        "levels": 2,
        "updated_at": games[0]["run"]["updated_at"],
    }
    assert games[0]["searching"] is True
    assert (games[1]["run"], games[1]["searching"]) == (None, False)
    assert games[1]["pitch"].startswith("A lamplighter")
    assert games[2]["released"] == "2026-11-16"


def test_a_game_keeps_its_run_while_the_next_game_takes_its_turn() -> None:
    report_run("comet_courier", 74.76, datetime(2026, 11, 1, tzinfo=UTC))
    report_run("blinkwisp", 12.5, datetime.now(UTC))

    searching = {game["slug"]: game["searching"] for game in client.get("/games").json()}

    assert client.get("/games/comet_courier/speedrun").json()["seconds"] == 74.76
    assert client.get("/games/blinkwisp/speedrun").json()["seconds"] == 12.5
    stream_outbox(COLLECTION)
    assert client.get("/live/speedrun").json()["game"]["id"] == "blinkwisp"
    assert searching == {"comet_courier": False, "blinkwisp": True, "zenith_rush": False}


def test_games_searched_off_the_stream_report_their_runs_without_touching_the_live_run() -> None:
    report_run("comet_courier", 74.76, datetime.now(UTC))
    body = snapshot("blinkwisp", 12.5, datetime.now(UTC))

    assert client.put("/games/blinkwisp/snapshot", content=body, headers=UPLOAD).status_code == 204

    searching = {game["slug"]: game["searching"] for game in client.get("/games").json()}
    live = {game["slug"]: game["live"] for game in client.get("/games").json()}
    assert searching == {"comet_courier": True, "blinkwisp": True, "zenith_rush": False}
    assert live == {"comet_courier": True, "blinkwisp": False, "zenith_rush": False}
    assert client.get("/games/blinkwisp/speedrun").json()["seconds"] == 12.5
    stream_outbox(COLLECTION)
    assert client.get("/live/speedrun").json()["game"]["id"] == "comet_courier"


def test_a_game_snapshot_needs_the_upload_key_and_its_own_run() -> None:
    body = snapshot("blinkwisp", 12.5, datetime.now(UTC))

    assert client.put("/games/blinkwisp/snapshot", content=body, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.put("/games/zenith_rush/snapshot", content=body, headers=UPLOAD).status_code == 422
    assert client.get("/games/zenith_rush/speedrun").status_code == 404


def test_a_game_keeps_what_its_run_reported_about_the_game() -> None:
    report_run("comet_courier", 74.76, datetime.now(UTC))
    report_run("blinkwisp", 12.5, datetime.now(UTC))

    learned = client.get("/games/comet_courier/knowledge").json()

    assert learned["sprites"] == SPRITES
    assert learned["knowledge"]["mechanics"] == []
    assert client.get("/games/zenith_rush/knowledge").status_code == 404


def test_a_game_whose_search_went_quiet_is_not_searching() -> None:
    report_run("comet_courier", 74.76, datetime(2026, 11, 1, tzinfo=UTC))

    assert client.get("/games").json()[0]["searching"] is False


def test_a_game_whose_turn_ended_is_not_searching_while_its_last_run_is_fresh() -> None:
    report_run("comet_courier", 74.76, datetime.now(UTC))
    turn_of(["blinkwisp", "zenith_rush"])

    assert client.get("/games").json()[0]["searching"] is False


def test_an_unknown_game_and_a_game_never_run_are_told_apart() -> None:
    assert client.get("/games/zenith_rush/speedrun").json()["detail"] == "Zenith Rush has not been run yet"
    assert client.get("/games/moon_miner/speedrun").json()["detail"] == "No RetroSpeedLab24 game is called moon_miner"
    assert client.get("/games/moon_miner/lab-runs").status_code == 404


def test_lab_runs_and_reports_belong_to_their_game() -> None:
    client.put("/lab-runs/blinkwisp/2026-11-14T1000", json=LAB_RUN, headers=UPLOAD)
    client.put("/lab-runs/zenith_rush/2026-11-14T1100", json=LAB_RUN, headers=UPLOAD)
    with Session(engine) as session:
        report = Report(game="blinkwisp", name="2026-11-14T1001.md", headline="Blinkwisp report", lines=[])
        session.add(report)
        session.flush()
        publish(session, LAB_REPORTS, report_key(report), report_payload(report))
        session.commit()
    stream_outbox(COLLECTION)

    runs = client.get("/games/blinkwisp/lab-runs").json()
    reports = client.get("/games/blinkwisp/reports").json()

    assert {run["game"] for run in runs} == {"blinkwisp"}
    assert [report["headline"] for report in reports] == ["Blinkwisp report"]
    assert client.get("/games/zenith_rush/reports").json() == []


def bumped(version: str) -> None:
    published(COLLECTION.replace("version: 1.0.0", f"version: {version}"))


def test_a_new_major_version_shows_nothing_of_the_ai_run_its_lab_runs_or_videos_before_it() -> None:
    report_run("comet_courier", 74.76, datetime.now(UTC))
    client.put("/lab-runs/comet_courier/2026-11-14T1000", json=LAB_RUN, headers=UPLOAD)
    client.put("/games/comet_courier/run.mp4/parts/0", params={"last": True}, content=MOVIE, headers=VIDEO_UPLOAD)

    bumped("1.4.2")
    kept = client.get("/games/comet_courier/speedrun").json()
    bumped("2.0.0")

    assert kept["seconds"] == 74.76 and kept["run_video"] == version(MOVIE)
    assert client.get("/games").json()[0]["run"] is None
    assert client.get("/games/comet_courier/speedrun").status_code == 404
    assert client.get("/games/comet_courier/knowledge").status_code == 404
    assert client.get("/games/comet_courier/run.mp4").status_code == 404
    assert client.get("/games/comet_courier/lab-runs").json() == []


def put_part(path: str, index: int, body: bytes, last: bool, headers: dict[str, str]) -> int:
    response = client.put(f"{path}/parts/{index}", params={"last": last}, content=body, headers=headers)
    return response.status_code


def test_a_game_keeps_its_movie_in_parts_and_plays_it_with_seeking() -> None:
    path = "/games/comet_courier/movie.mp4"
    assert client.get(path).status_code == 404
    assert put_part(path, 0, MOVIE, True, MP4) == 422
    assert put_part(path, 0, MOVIE, True, {**UPLOAD, "Content-Type": "image/jpeg"}) == 415
    assert put_part(path, 1, MOVIE, True, VIDEO_UPLOAD) == 409
    assert put_part("/games/nobody/movie.mp4", 0, MOVIE, True, VIDEO_UPLOAD) == 404
    assert put_part("/games/comet_courier/trailer.mp4", 0, MOVIE, True, VIDEO_UPLOAD) == 422

    assert put_part(path, 0, MOVIE[:500], False, VIDEO_UPLOAD) == 204
    assert client.get(path).status_code == 404
    assert put_part(path, 1, MOVIE[500:], True, VIDEO_UPLOAD) == 204

    whole = client.get(path)
    seek = client.get(path, headers={"Range": "bytes=100-199"})
    assert whole.content == MOVIE and whole.headers["content-type"] == "video/mp4"
    assert whole.headers["etag"] == f'"{version(MOVIE)}"'
    assert whole.headers["cache-control"] == "no-cache"
    assert seek.status_code == 206 and seek.content == MOVIE[100:200]


def test_an_oversized_movie_is_refused_and_the_served_one_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    path = "/games/blinkwisp/movie.mp4"
    assert put_part(path, 0, MOVIE, True, VIDEO_UPLOAD) == 204
    monkeypatch.setattr(video_module, "MAX_BYTES", 600)

    assert put_part(path, 0, MOVIE[:500], False, VIDEO_UPLOAD) == 204
    assert put_part(path, 1, MOVIE[500:], True, VIDEO_UPLOAD) == 413
    assert put_part(path, 1, MOVIE[500:], True, VIDEO_UPLOAD) == 409
    assert client.get(path).content == MOVIE


def test_a_part_sent_again_replaces_itself_so_an_upload_resumes_where_it_failed() -> None:
    path = "/games/blinkwisp/compare.mp4"
    assert put_part(path, 0, MOVIE[:300], False, VIDEO_UPLOAD) == 204
    assert put_part(path, 1, MOVIE[300:600], False, VIDEO_UPLOAD) == 204
    assert put_part(path, 1, MOVIE[300:600], False, VIDEO_UPLOAD) == 204
    assert put_part(path, 3, MOVIE[600:], True, VIDEO_UPLOAD) == 409
    assert put_part(path, 2, MOVIE[600:], True, VIDEO_UPLOAD) == 204

    assert client.get(path).content == MOVIE
    assert client.head(path).headers["etag"] == f'"{version(MOVIE)}"'
    assert put_part(path, 2, MOVIE[600:], True, VIDEO_UPLOAD) == 409


def test_every_level_of_a_game_has_its_own_best_video() -> None:
    assert client.get("/games/zenith_rush/levels/3.mp4").status_code == 404
    assert put_part("/games/zenith_rush/levels/3.mp4", 0, MOVIE, True, VIDEO_UPLOAD) == 204
    assert put_part("/games/zenith_rush/levels/0.mp4", 0, MOVIE, True, VIDEO_UPLOAD) == 422
    assert put_part("/games/zenith_rush/levels/33.mp4", 0, MOVIE, True, VIDEO_UPLOAD) == 422

    assert client.get("/games/zenith_rush/levels/3.mp4").content == MOVIE
    assert client.get("/games/zenith_rush/levels/4.mp4").status_code == 404


def test_the_full_run_and_the_movie_a_game_holds_are_named_by_its_run() -> None:
    report_run("zenith_rush", 74.76, datetime.now(UTC))
    held = client.get("/games/zenith_rush/speedrun").json()
    assert (held["run_video"], held["movie_video"]) == (None, None)

    assert put_part("/games/zenith_rush/run.mp4", 0, MOVIE[::-1], True, VIDEO_UPLOAD) == 204
    assert put_part("/games/zenith_rush/movie.mp4", 0, MOVIE, True, VIDEO_UPLOAD) == 204

    held = client.get("/games/zenith_rush/speedrun").json()
    assert (held["run_video"], held["movie_video"]) == (version(MOVIE[::-1]), version(MOVIE))
    assert client.get("/games/zenith_rush/run.mp4").content == MOVIE[::-1]


def test_a_rendered_story_intro_is_served_and_named_by_the_run() -> None:
    report_run("zenith_rush", 74.76, datetime.now(UTC))
    assert client.get("/games/zenith_rush/story.mp4").status_code == 404
    assert client.get("/games/zenith_rush/speedrun").json()["story_video"] is None

    game = next(entry for entry in client.get("/games").json() if entry["slug"] == "zenith_rush")
    videos_module.game_videos("zenith_rush", game["version"]).story.save_part(0, MOVIE, True)

    assert client.get("/games/zenith_rush/story.mp4").content == MOVIE
    assert client.get("/games/zenith_rush/speedrun").json()["story_video"] == version(MOVIE)


def test_the_stream_plays_the_videos_of_the_game_on_stream() -> None:
    level = {"version": "abc123", "every": 6, "keys": ["lives", "x"], "samples": [[3, None], [3, 120]]}
    report_run("comet_courier", 74.76, datetime.now(UTC))
    for game, body in (("comet_courier", MOVIE), ("blinkwisp", MOVIE[::-1])):
        for video in ("movie.mp4", "compare.mp4", "levels/2.mp4"):
            assert put_part(f"/games/{game}/{video}", 0, body, True, VIDEO_UPLOAD) == 204
    assert client.put("/games/comet_courier/movie-ram.json", json=level).status_code == 422
    assert (
        client.put("/games/comet_courier/movie-ram.json", json={**level, "version": "../x"}, headers=UPLOAD).status_code
        == 422
    )
    assert client.put("/games/comet_courier/movie-ram.json", json=level, headers=UPLOAD).status_code == 204

    for video in ("movie.mp4", "compare.mp4", "levels/2.mp4"):
        assert client.get(f"/live/{video}").content == MOVIE
    memory = client.get("/live/movie-ram.json", params={"v": "abc123"})
    assert memory.json() == level and memory.headers["etag"] == '"abc123"'
    assert client.get("/live/movie-ram.json", params={"v": "def456"}).status_code == 404
    assert client.get("/live/movie-ram.json", params={"v": "../x"}).status_code == 422

    report_run("blinkwisp", 12.5, datetime.now(UTC))
    assert client.get("/live/movie.mp4").content == MOVIE[::-1]
    assert client.get("/live/movie-ram.json", params={"v": "abc123"}).status_code == 404


def chunks(body: bytes) -> Iterator[bytes]:
    yield body[: len(body) // 2]
    yield body[len(body) // 2 :]


def test_an_upload_over_its_cap_is_refused_while_it_streams_in(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(videos_module, "PART_MAX_BYTES", 100)
    monkeypatch.setattr(live_router, "SNAPSHOT_MAX_BYTES", 100)
    monkeypatch.setattr(live_router, "ATTEMPTS_MAX_BYTES", 100)
    video = "/games/comet_courier/compare.mp4"
    attempts = {**UPLOAD, "X-Seeds": "1"}

    assert put_part(video, 0, MOVIE, True, VIDEO_UPLOAD) == 413
    streamed = client.put(f"{video}/parts/0", params={"last": True}, content=chunks(MOVIE), headers=VIDEO_UPLOAD)
    assert streamed.status_code == 413
    assert client.put("/live/snapshot", content=chunks(bytes(200)), headers=UPLOAD).status_code == 413
    assert client.put("/live/attempts.jpg", content=b"\xff\xd8" + bytes(200), headers=attempts).status_code == 413


def test_a_live_run_must_name_a_collection_game() -> None:
    body = snapshot("../../escape", 30.0, datetime.now(UTC))
    live_before = [game["live"] for game in client.get("/games").json()]

    refused = client.put("/live/snapshot", content=body, headers=UPLOAD)

    assert refused.status_code == 422
    assert "no RetroSpeedLab24 game" in refused.json()["detail"]
    assert [game["live"] for game in client.get("/games").json()] == live_before


def test_videos_of_an_old_major_version_an_old_layout_or_a_removed_game_are_pruned(tmp_path: Path) -> None:
    games = tmp_path / "games"
    kept = [
        games / "comet" / "2" / "run.mp4",
        games / "comet" / "2" / "levels" / "1.mp4",
        games / "zest" / "1" / "movie.mp4",
    ]
    stale = [games / "comet" / "1" / "run.mp4", games / "comet" / "levels" / "1.mp4", games / "comet" / "movie.mp4"]
    gone = games / "hourglass" / "1" / "run.mp4"
    for video in [*kept, *stale, gone]:
        video.parent.mkdir(parents=True, exist_ok=True)
        video.write_bytes(b"mp4")
    videos_module.prune_videos(games, {"comet": "2.0.2", "zest": "1.4.0"})
    assert all(video.is_file() for video in kept)
    assert sorted(path.name for path in (games / "comet").iterdir()) == ["2"]
    assert sorted(path.name for path in games.iterdir()) == ["comet", "zest"]


def test_nothing_is_pruned_before_the_first_video_arrives(tmp_path: Path) -> None:
    videos_module.prune_videos(tmp_path / "games", {"comet": "2.0.2"})
    assert not (tmp_path / "games").exists()


async def served_while_the_pool_is_full(method: str, url: str, body: bytes | None) -> int:
    held = database.engine.connect()
    asyncio.get_running_loop().call_later(0.2, held.close)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as served:
        return (await served.request(method, url, content=body, headers=UPLOAD)).status_code


@pytest.mark.parametrize(
    ("method", "url", "status"),
    [("GET", "/games", 200), ("PUT", "/games/blinkwisp/snapshot", 204), ("PUT", "/live/snapshot", 204)],
)
def test_a_request_waits_for_a_free_connection_without_stopping_the_server(
    monkeypatch: pytest.MonkeyPatch, method: str, url: str, status: int
) -> None:
    monkeypatch.setattr(database, "engine", create_engine(DATABASE_URL, pool_size=1, max_overflow=0, pool_timeout=2))
    body = snapshot("blinkwisp", 12.5, datetime.now(UTC)) if method == "PUT" else None

    assert asyncio.run(served_while_the_pool_is_full(method, url, body)) == status
