import shutil
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pytest
import respx
from deltalake import write_deltalake
from fastapi.testclient import TestClient

from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import SEARCH_TURNS, SEARCH_WORKER_KINDS, TRAINING_ROUNDS
from retrospeedlab.backend.main import app

from .test_games import COLLECTION, published

GAME = "comet_courier"
STARTED = datetime(2026, 11, 21, 10, tzinfo=UTC)

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_lake() -> Iterator[None]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    published(COLLECTION)
    with respx.mock(assert_all_called=False):
        yield


def written(table: lake.LakeTable, rows: list[dict[str, object]]) -> None:
    write_deltalake(table.uri, pa.Table.from_pylist(rows), mode="overwrite")


def turn(game: str, index: int, arm: str) -> dict[str, object]:
    return {
        "game": game,
        "turn": index,
        "arm": arm,
        "game_version": "1.4.0",
        "started_at": STARTED + timedelta(hours=2 * index),
        "ended_at": STARTED + timedelta(hours=2 * index + 2),
        "running": False,
        "minutes": 120,
        "frames_saved": 240 * index,
        "frames_saved_per_hour": 120.0 * index,
        "attempts_per_second": 4.5,
        "best_seconds": 300.0 - index,
        "new_records": 1,
        "crossings": 900,
        "stuck_states": 2,
        "computed_at": STARTED,
    }


def kind(index: int, name: str, share: float) -> dict[str, object]:
    head = {"game": GAME, "turn": index, "kind": name, "arm": "bandit", "workers": 2, "minutes": 120}
    return head | {"frames_saved_per_worker_second": 0.02, "worker_share": share, "computed_at": STARTED}


def training_round(index: int) -> dict[str, object]:
    head = {"game": GAME, "run": "4442a7a3", "round": index, "game_version": "1.4.0", "release": "lab24"}
    times = {"started_at": STARTED, "ended_at": STARTED + timedelta(hours=1), "computed_at": STARTED}
    metrics = {"reward": 10.0 * index, "reward_trend": 5.0 * index, "exits": 1.0, "episodes": 4.0}
    learning = {"exit_rate": 0.25, "entropy": 1.2, "explained_variance": 0.4, "loss": None if index == 1 else 0.5}
    return head | times | metrics | learning


def test_a_game_without_tracked_turns_or_training_gets_empty_lists() -> None:
    assert client.get(f"/lakehouse/turns/{GAME}").json() == {"game": GAME, "turns": [], "kinds": []}
    training = client.get(f"/lakehouse/training/{GAME}").json()
    assert training == {"game": GAME, "game_version": None, "started_at": None, "ended_at": None, "rounds": []}
    assert client.get("/lakehouse/turns/no_such_game").status_code == 404


def test_the_newest_turns_of_a_game_are_served_in_order_with_their_worker_kinds() -> None:
    written(
        SEARCH_TURNS, [turn(GAME, index, "bandit") for index in range(70, 0, -1)] + [turn("blinkwisp", 1, "holdout")]
    )
    written(SEARCH_WORKER_KINDS, [kind(5, "scout", 0.6), kind(70, "scout", 0.75), kind(70, "polisher", 0.25)])

    served = client.get(f"/lakehouse/turns/{GAME}").json()

    assert [item["turn"] for item in served["turns"]] == list(range(11, 71))
    assert [(item["turn"], item["kind"]) for item in served["kinds"]] == [(70, "polisher"), (70, "scout")]


def test_the_training_curve_of_the_newest_ppo_run_is_served_by_round() -> None:
    written(TRAINING_ROUNDS, [training_round(index) for index in (3, 1, 2)])

    served = client.get(f"/lakehouse/training/{GAME}").json()

    assert [item["reward"] for item in served["rounds"]] == [10.0, 20.0, 30.0]
    assert served["game_version"] == "1.4.0"
    assert served["rounds"][0]["loss"] is None
