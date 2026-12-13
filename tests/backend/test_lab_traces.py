import shutil
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path

import pyarrow as pa
import pytest
from deltalake import write_deltalake
from fastapi.testclient import TestClient

from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import CONTENT_RANKING, LAB_RUN_TRACES, LAB_TRACE_DAILY, PROMOTION_ROI
from retrospeedlab.backend.main import app

STARTED = datetime(2026, 11, 21, 7, 35, tzinfo=UTC)
COMPUTED_AT = datetime(2026, 11, 21, 9, 10, tzinfo=UTC)
RUN = {
    "game": "comet_courier",
    "stamp": "2026-11-21T0735",
    "outcome": "deployed",
    "started_at": STARTED,
    "rounds": 2,
    "minutes": 41.5,
    "model": "claude-opus-5-5",
    "cost_usd": 3.25,
    "turns": 60,
    "tool_calls": 140,
    "tool_errors": 3,
    "subagents": 4,
    "tokens": 900_000,
    "input_tokens": 2_000,
    "output_tokens": 40_000,
    "cache_read_tokens": 800_000,
    "cache_creation_tokens": 58_000,
    "commits": 2,
    "frames_saved": None,
    "frames_per_dollar": None,
    "computed_at": COMPUTED_AT,
}
DAY = {
    "date": date(2026, 11, 21),
    "game": "comet_courier",
    "runs": 1,
    "rounds": 2,
    "minutes": 41.5,
    "cost_usd": 3.25,
    "turns": 60,
    "tool_calls": 140,
    "tool_errors": 3,
    "subagents": 4,
    "tokens": 900_000,
    "input_tokens": 2_000,
    "output_tokens": 40_000,
    "cache_read_tokens": 800_000,
    "cache_creation_tokens": 58_000,
    "computed_at": COMPUTED_AT,
}
VARIANT = {
    "channel": "youtube",
    "kind": "spotlight",
    "variant": 1,
    "drafts": 4,
    "cost_usd": 0.8,
    "views": 1_200,
    "likes": 30,
    "follows": 2,
    "views_per_dollar": 1_500.0,
    "views_lower": 900.0,
    "views_upper": 2_100.0,
    "likes_per_dollar": 37.5,
    "likes_lower": 20.0,
    "likes_upper": 55.0,
    "computed_at": COMPUTED_AT,
}

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_lake() -> Iterator[None]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    yield


def written(table: lake.LakeTable, row: dict[str, object]) -> None:
    write_deltalake(table.uri, pa.Table.from_pylist([row]), mode="overwrite")
    lake.served_rows.clear()


def test_the_traced_lab_runs_come_per_run_and_per_day() -> None:
    written(LAB_RUN_TRACES, RUN)
    written(LAB_TRACE_DAILY, DAY)
    found = client.get("/lakehouse/lab-traces").raise_for_status().json()
    [run] = found["runs"]
    assert (run["rounds"], run["output_tokens"], run["model"]) == (2, 40_000, "claude-opus-5-5")
    assert found["days"] == [{key: DAY[key] for key in found["days"][0]} | {"date": "2026-11-21"}]


def test_no_traced_runs_yet_is_empty() -> None:
    assert client.get("/lakehouse/lab-traces").raise_for_status().json() == {"days": [], "runs": []}


def test_the_promotion_variants_come_with_their_reach_per_dollar() -> None:
    written(PROMOTION_ROI, VARIANT)
    [variant] = client.get("/lakehouse/promotion").raise_for_status().json()
    assert (variant["channel"], variant["kind"], variant["variant"], variant["views_per_dollar"]) == (
        "youtube",
        "spotlight",
        1,
        1_500.0,
    )


def test_the_bluesky_dimensions_come_with_their_engagement_per_post() -> None:
    ranked = {"lower": 1.0, "upper": 4.0, "share": 0.5, "computed_at": COMPUTED_AT}
    rows = [
        {"surface": "bluesky_hook", "item": "question", "exposures": 3.6, "outcomes": 9.0, "mean": 2.5, **ranked},
        {"surface": "bluesky_hook", "item": "number", "exposures": 4.0, "outcomes": 14.0, "mean": 3.4, **ranked},
        {"surface": "home_games", "item": "drumfort", "exposures": 90.0, "outcomes": 9.0, "mean": 0.1, **ranked},
    ]
    write_deltalake(CONTENT_RANKING.uri, pa.Table.from_pylist(rows), mode="overwrite")
    lake.served_rows.clear()
    found = client.get("/lakehouse/promotion/dimensions").raise_for_status().json()
    assert [(row["dimension"], row["value"], row["posts"], row["per_post"]) for row in found] == [
        ("hook", "number", 4.0, 3.4),
        ("hook", "question", 3.6, 2.5),
    ]
