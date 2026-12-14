from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from retrospeedlab.backend.config import UPLOAD_API_KEY
from retrospeedlab.backend.games import collection
from retrospeedlab.backend.main import app
from retrospeedlab.backend.rotation import router as rotation
from retrospeedlab.backend.rotation.model import Schedule, ScheduledTurn, StreamGame
from retrospeedlab.backend.tech_stack.collection import CollectionFile
from retrospeedlab.backend.tech_stack.model import CollectionGame

client = TestClient(app)
START = datetime(2026, 11, 16, 14, tzinfo=UTC)
TURN = timedelta(hours=2)
COMET = StreamGame(slug="comet_courier", title="Comet Courier")
DRUM = StreamGame(slug="drumfort", title="Drumfort")
TITLES = {COMET.slug: COMET.title, DRUM.slug: DRUM.title}


def turn(index: int, best_runs: bool, games: list[str]) -> ScheduledTurn:
    return ScheduledTurn(
        starts_at=START + index * TURN, ends_at=START + (index + 1) * TURN, best_runs=best_runs, games=games
    )


SCHEDULE = Schedule(turns=[turn(0, False, ["comet_courier", "drumfort"]), turn(1, True, ["drumfort", "comet_courier"])])


def test_a_turn_that_has_ended_leaves_the_schedule() -> None:
    shows = rotation.upcoming(SCHEDULE, TITLES, False, START + TURN)

    assert len(shows) == 1
    assert shows[0].best_runs
    assert shows[0].featured is None
    assert shows[0].games == [DRUM, COMET]


def test_the_first_game_is_on_stream_unless_the_engagement_ranking_picks_among_the_turns_games() -> None:
    assert rotation.upcoming(SCHEDULE, TITLES, False, START)[0].featured == COMET
    assert rotation.upcoming(SCHEDULE, TITLES, True, START)[0].featured is None


def test_the_runner_publishes_the_schedule_the_stream_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rotation, "utc_now", lambda: START + TURN)
    monkeypatch.setattr(rotation, "latest_report", lambda session, live: START + TURN)
    day = date(2026, 11, 14)
    games = [
        CollectionGame(
            number=1, slug=COMET.slug, title=COMET.title, version="1.0.0", released=day, genre="Shooter", pitch="A."
        ),
        CollectionGame(
            number=2, slug=DRUM.slug, title=DRUM.title, version="1.0.0", released=day, genre="Defense", pitch="B."
        ),
    ]
    collection.COLLECTION = CollectionFile(title="RetroSpeedLab24", games=games)
    rotation.store.published = None

    assert client.get("/rotation").status_code == 404
    assert (
        client.put("/rotation", json=SCHEDULE.model_dump(mode="json"), headers={"x-api-key": "wrong"}).status_code
        == 401
    )
    published = client.put("/rotation", json=SCHEDULE.model_dump(mode="json"), headers={"x-api-key": UPLOAD_API_KEY})

    assert published.status_code == 204
    assert rotation.ScheduleStore(rotation.store.path).published == rotation.store.published
    shows = client.get("/rotation").json()["shows"]
    assert [(show["best_runs"], show["featured"]) for show in shows] == [(True, None)]


def test_a_schedule_naming_a_game_the_collection_lacks_fails_until_the_collection_knows_it() -> None:
    unknown = Schedule(turns=[turn(0, False, ["keytooth"])])
    with pytest.raises(HTTPException, match="503"):
        rotation.upcoming(unknown, TITLES, False, START)
