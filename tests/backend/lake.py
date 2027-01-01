import json
from datetime import datetime
from typing import Any

import pyarrow as pa
import yaml
from deltalake import write_deltalake
from sqlalchemy import select
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import (
    GAME_PLAYS,
    GAME_RUNS,
    GAMES,
    HIGHSCORES,
    ITCH_PLAYS,
    LEVEL_RUNS,
    LIVE_RUN,
    REPORTS,
    LakeTable,
)
from retrospeedlab.backend.lakehouse.outbox import HIGHSCORES as HIGHSCORE_TOPIC
from retrospeedlab.backend.lakehouse.outbox import LAB_REPORTS, RUNS_LIVE, RUNS_SNAPSHOTS, LakeEvent
from retrospeedlab.backend.lakehouse.outbox import LEVEL_RUNS as LEVEL_RUN_TOPIC

PLAYS = pa.schema(
    [
        ("game", pa.string()),
        ("mode", pa.string()),
        ("window", pa.string()),
        ("started", pa.int64()),
        ("won", pa.int64()),
        ("measured_at", pa.timestamp("us", tz="UTC")),
        ("computed_at", pa.timestamp("us", tz="UTC")),
    ]
)
SCHEMAS = {
    LIVE_RUN: pa.schema(
        [("slot", pa.string()), ("game", pa.string()), ("event_id", pa.int64()), ("payload", pa.string())]
    ),
    GAME_RUNS: pa.schema([("game", pa.string()), ("event_id", pa.int64()), ("payload", pa.string())]),
    REPORTS: pa.schema(
        [
            ("id", pa.int64()),
            ("game", pa.string()),
            ("name", pa.string()),
            ("headline", pa.string()),
            ("lines", pa.list_(pa.string())),
            ("created", pa.timestamp("us", tz="UTC")),
            ("updated", pa.timestamp("us", tz="UTC")),
        ]
    ),
    HIGHSCORES: pa.schema(
        [
            ("id", pa.int64()),
            ("game", pa.string()),
            ("version", pa.string()),
            ("name", pa.string()),
            ("frames", pa.int64()),
            ("set_at", pa.timestamp("us", tz="UTC")),
        ]
    ),
    LEVEL_RUNS: pa.schema(
        [
            ("id", pa.int64()),
            ("game", pa.string()),
            ("version", pa.string()),
            ("name", pa.string()),
            ("level", pa.int64()),
            ("frames", pa.int64()),
            ("set_at", pa.timestamp("us", tz="UTC")),
        ]
    ),
    GAMES: pa.schema(
        [
            ("number", pa.int32()),
            ("slug", pa.string()),
            ("title", pa.string()),
            ("version", pa.string()),
            ("genre", pa.string()),
            ("pitch", pa.string()),
        ]
    ),
    GAME_PLAYS: PLAYS,
    ITCH_PLAYS: PLAYS,
}


def write(table: LakeTable, rows: list[dict[str, Any]]) -> None:
    write_deltalake(table.uri, pa.Table.from_pylist(rows, schema=SCHEMAS[table]), mode="overwrite")


def newest(events: list[LakeEvent], topics: tuple[str, ...]) -> dict[str, LakeEvent]:
    return {event.key: event for event in events if event.topic in topics}


def stream_outbox(collection: str) -> None:
    with Session(engine) as session:
        events = list(session.scalars(select(LakeEvent).order_by(LakeEvent.id)))
    live = [event for event in events if event.topic == RUNS_LIVE][-1:]
    runs = newest(events, (RUNS_LIVE, RUNS_SNAPSHOTS))
    write(LIVE_RUN, [{"slot": "live", "game": e.key, "event_id": e.id, "payload": json.dumps(e.payload)} for e in live])
    write(GAME_RUNS, [{"game": key, "event_id": e.id, "payload": json.dumps(e.payload)} for key, e in runs.items()])
    write(REPORTS, [report(event.payload) for event in newest(events, (LAB_REPORTS,)).values()])
    write(HIGHSCORES, [highscore(event.payload) for event in newest(events, (HIGHSCORE_TOPIC,)).values()])
    write(LEVEL_RUNS, [highscore(event.payload) for event in newest(events, (LEVEL_RUN_TOPIC,)).values()])
    write(GAMES, yaml.safe_load(collection)["games"])
    lake.live_rows.clear()
    lake.served_rows.clear()


def report(payload: dict[str, Any]) -> dict[str, Any]:
    created, updated = datetime.fromisoformat(payload["created"]), datetime.fromisoformat(payload["updated"])
    return {**payload, "created": created, "updated": updated}


def highscore(payload: dict[str, Any]) -> dict[str, Any]:
    return {**payload, "set_at": datetime.fromisoformat(payload["set_at"])}
