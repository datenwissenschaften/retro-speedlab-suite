from datetime import timedelta

import pyarrow as pa
from deltalake import write_deltalake
from fastapi.testclient import TestClient

from retrospeedlab.backend.database import utc_now
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import LAB_EXPERIMENTS, LAB_STATUS, SEARCH_PULSE
from retrospeedlab.backend.main import app

client = TestClient(app)
STAMP = pa.timestamp("us", tz="UTC")


def write(table: lake.LakeTable, rows: list[dict], schema: pa.Schema) -> None:
    write_deltalake(table.uri, pa.Table.from_pylist(rows, schema=schema), mode="overwrite")
    lake.live_rows.clear()
    lake.served_rows.clear()


PULSE = pa.schema(
    [
        ("game", pa.string()),
        ("attempts_last_hour", pa.int64()),
        ("attempts_per_minute", pa.float64()),
        ("crossings_last_hour", pa.int64()),
        ("frames_saved_last_hour", pa.int64()),
        ("improvements_last_hour", pa.int64()),
        ("records_last_hour", pa.int64()),
        ("last_event_at", STAMP),
        ("updated_at", STAMP),
    ]
)
LAB = pa.schema(
    [
        ("slot", pa.string()),
        ("game", pa.string()),
        ("stamp", pa.string()),
        ("kind", pa.string()),
        ("outcome", pa.string()),
        ("commits", pa.int64()),
        ("last_event_at", STAMP),
        ("updated_at", STAMP),
    ]
)


def pulse(game: str, age: timedelta) -> dict:
    at = utc_now() - age
    return {
        "game": game,
        "attempts_last_hour": 30,
        "attempts_per_minute": 0.6,
        "crossings_last_hour": 4,
        "frames_saved_last_hour": 120,
        "improvements_last_hour": 3,
        "records_last_hour": 1,
        "last_event_at": at,
        "updated_at": utc_now() - timedelta(minutes=2),
    }


def test_the_live_pulse_shows_only_fresh_numbers() -> None:
    write(SEARCH_PULSE, [pulse("comet_courier", timedelta(minutes=40)), pulse("blinkwisp", timedelta(hours=2))], PULSE)
    lab = {"slot": "lab", "game": "comet_courier", "stamp": "2026-11-15T1935", "kind": "judging", "outcome": None}
    write(LAB_STATUS, [{**lab, "commits": None, "last_event_at": utc_now(), "updated_at": utc_now()}], LAB)
    body = client.get("/lakehouse/live").json()
    assert [item["game"] for item in body["search"]] == ["comet_courier"]
    assert body["search"][0]["frames_saved_last_hour"] == 120
    assert body["lab"]["kind"] == "judging"
    assert body["policy"] == [] and body["chat"] is None


def test_experiments_group_their_metrics_per_change() -> None:
    schema = pa.schema(
        [
            ("game", pa.string()),
            ("stamp", pa.string()),
            ("changed_at", STAMP),
            ("metric", pa.string()),
            ("better", pa.string()),
            ("control_n", pa.int64()),
            ("treatment_n", pa.int64()),
            ("enough", pa.bool_()),
            *((name, pa.float64()) for name in ("control_estimate", "treatment_estimate", "effect", "ci_lower")),
            *((name, pa.float64()) for name in ("ci_upper", "confidence", "p_value", "holm_p", "bh_p")),
            ("verdict", pa.string()),
            ("computed_at", STAMP),
        ]
    )
    empty = dict.fromkeys(("control_estimate", "treatment_estimate", "effect", "ci_lower", "ci_upper"))
    base = {"game": "comet_courier", "stamp": "2026-11-15T0135", "changed_at": utc_now(), "computed_at": utc_now()}
    rows = [
        {**base, **empty, "metric": metric, "better": "higher", "control_n": 3, "treatment_n": 2, "enough": False}
        | {"confidence": None, "p_value": None, "holm_p": None, "bh_p": None, "verdict": "not enough data yet"}
        for metric in ("crossing_rate", "frames_saved_per_hour")
    ]
    write(LAB_EXPERIMENTS, rows, schema)
    [change] = client.get("/lakehouse/experiments/comet_courier").json()
    assert [metric["metric"] for metric in change["metrics"]] == ["frames_saved_per_hour", "crossing_rate"]
    assert client.get("/lakehouse/experiments/blinkwisp").json() == []
