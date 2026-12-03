import shutil
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pyarrow as pa
import pytest
import respx
from deltalake import write_deltalake
from fastapi.testclient import TestClient

from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import SEARCH_ALLOCATION, SEARCH_BANDIT
from retrospeedlab.backend.main import app

from .test_games import COLLECTION, published

GAME = "comet_courier"
COMPUTED_AT = datetime(2026, 11, 16, 2, 40, tzinfo=UTC)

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
    lake.served_rows.clear()


def kind(game: str, role: str, share: float) -> dict[str, object]:
    return {
        "game": game,
        "role": role,
        "share": share,
        "best_probability": share,
        "saved": 900,
        "improvements": 3,
        "worker_seconds": 7200.0,
        "rate_mean": 0.12,
        "rate_lower": 0.05,
        "rate_upper": 0.2,
        "days": 14,
        "computed_at": COMPUTED_AT,
    }


def test_a_game_without_a_recommendation_gets_none() -> None:
    assert client.get(f"/lakehouse/allocation/{GAME}").json() == {"game": GAME, "computed_at": None, "kinds": []}
    assert client.get("/lakehouse/bandit").json() is None
    assert client.get("/lakehouse/allocation/no_such_game").status_code == 404


def test_the_recommended_shares_of_a_game_are_served_from_delta() -> None:
    written(SEARCH_ALLOCATION, [kind(GAME, "scout", 0.3), kind(GAME, "polisher", 0.7), kind("blinkwisp", "scout", 1.0)])

    allocation = client.get(f"/lakehouse/allocation/{GAME}").json()

    assert [(item["role"], item["share"]) for item in allocation["kinds"]] == [("polisher", 0.7), ("scout", 0.3)]
    assert allocation["computed_at"].startswith("2026-11-16T02:40")


def test_the_bandit_comparison_is_served_with_its_interval() -> None:
    estimates = {"control_estimate": 100.0, "treatment_estimate": 130.0, "effect": 30.0, "ci_lower": 4.0}
    row = {"metric": "frames_saved_per_hour", "better": "higher", "control_n": 14, "treatment_n": 52, "enough": True}
    tail = {"ci_upper": 56.0, "confidence": 0.95, "p_value": 0.02, "verdict": "better", "computed_at": COMPUTED_AT}
    written(SEARCH_BANDIT, [row | estimates | tail])

    comparison = client.get("/lakehouse/bandit").json()

    assert (comparison["verdict"], comparison["ci_lower"], comparison["treatment_n"]) == ("better", 4.0, 52)
