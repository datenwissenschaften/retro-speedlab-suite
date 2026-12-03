from datetime import timedelta
from sqlite3 import Cursor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, event, select
from sqlalchemy.engine import ExecutionContext
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.lakehouse import outbox
from retrospeedlab.backend.lakehouse.outbox import RunOutbox
from retrospeedlab.backend.main import app

UPLOAD = {"X-API-Key": "upload-key"}
GAME = "pixel-pilgrim"
RUN = {
    "outcome": "deployed",
    "cost_usd": 1.98,
    "minutes": 9.0,
    "turns": 68,
    "subagents": 4,
    "commits": 6,
    "tool_errors": 1,
    "timeline": {"lanes": ["lead"], "blocks": [], "handoffs": []},
}

client = TestClient(app)
SETTLED_FOR = outbox.SETTLED_FOR


@pytest.fixture(autouse=True)
def fresh_database(monkeypatch: pytest.MonkeyPatch) -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    outbox.runs.sent.clear()
    monkeypatch.setattr(outbox, "SETTLED_FOR", timedelta(0))


def events(after: int) -> list[dict]:
    response = client.get("/lakehouse/events", params={"after": after, "limit": 100}, headers=UPLOAD)
    response.raise_for_status()
    return response.json()["events"]


def test_events_need_the_upload_key() -> None:
    assert client.get("/lakehouse/events", params={"after": 0, "limit": 10}).status_code == 422
    wrong = client.get("/lakehouse/events", params={"after": 0, "limit": 10}, headers={"X-API-Key": "wrong"})
    assert wrong.status_code == 401


def test_a_lab_run_becomes_an_event_after_the_cursor() -> None:
    client.put(f"/lab-runs/{GAME}/2026-11-15T0135", json=RUN, headers=UPLOAD).raise_for_status()
    [event] = events(0)
    assert event["topic"] == "lab.runs"
    assert event["key"] == f"{GAME}/2026-11-15T0135"
    assert event["payload"]["outcome"] == "deployed"
    assert event["payload"]["timeline"]["lanes"] == ["lead"]
    assert events(event["id"]) == []


def test_an_unchanged_run_is_published_once_a_minute() -> None:
    runs = RunOutbox()
    with Session(engine) as session:
        runs.publish(session, outbox.RUNS_LIVE, GAME, {"seconds": 1.0, "updated_at": "a"})
        runs.publish(session, outbox.RUNS_LIVE, GAME, {"seconds": 1.0, "updated_at": "b"})
        runs.publish(session, outbox.RUNS_LIVE, GAME, {"seconds": 0.9, "updated_at": "c"})
        session.commit()
    assert [event["payload"]["seconds"] for event in events(0)] == [1.0, 0.9]


def test_backfill_publishes_every_stored_lab_run() -> None:
    client.put(f"/lab-runs/{GAME}/2026-11-15T0135", json=RUN, headers=UPLOAD).raise_for_status()
    response = client.post("/lakehouse/backfill", headers=UPLOAD)
    assert response.json() == {"events": 1}
    assert [event["topic"] for event in events(0)] == ["lab.runs", "lab.runs"]


def test_relay_poll_only_reads_retained_events() -> None:
    now = outbox.utc_now()
    with Session(engine) as session:
        session.add_all(
            [
                outbox.LakeEvent(
                    topic=outbox.RUNS_LIVE,
                    key=GAME,
                    payload={"seconds": 2.0},
                    created=now - outbox.KEPT_FOR - timedelta(minutes=1),
                ),
                outbox.LakeEvent(topic=outbox.RUNS_LIVE, key=GAME, payload={"seconds": 1.0}, created=now),
            ]
        )
        session.commit()

    statements: list[str] = []

    def capture(
        _connection: Connection,
        _cursor: Cursor,
        statement: str,
        _parameters: object,
        _context: ExecutionContext,
        _executemany: bool,
    ) -> None:
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", capture)
    try:
        assert [item["payload"]["seconds"] for item in events(0)] == [1.0]
    finally:
        event.remove(engine, "before_cursor_execute", capture)

    assert len(statements) == 1
    assert statements[0].startswith("SELECT")
    with Session(engine) as session:
        waiting, _ = outbox.relay_polls.waiting(session)
        assert waiting == 1
        assert outbox.oldest_after(session, outbox.RUNS_LIVE, now - 2 * outbox.KEPT_FOR) == now
        assert len(list(session.scalars(select(outbox.LakeEvent)))) == 2

    outbox.prune_expired_events()
    with Session(engine) as session:
        retained = session.scalars(select(outbox.LakeEvent)).one()
        assert retained.payload["seconds"] == 1.0


def test_an_event_is_kept_only_when_the_transaction_of_its_row_commits() -> None:
    with Session(engine) as session:
        outbox.publish(session, outbox.HOST_METRICS, "main", {"host": "main"})
        session.rollback()
    with Session(engine) as session:
        assert list(session.scalars(select(outbox.LakeEvent))) == []


def test_the_relay_reads_an_event_only_once_it_is_ten_seconds_old(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(outbox, "SETTLED_FOR", SETTLED_FOR)
    now = outbox.utc_now()
    with Session(engine) as session:
        for seconds in (11.0, 1.0):
            payload = {"seconds": seconds}
            created = now - timedelta(seconds=seconds)
            session.add(outbox.LakeEvent(topic=outbox.RUNS_LIVE, key=GAME, payload=payload, created=created))
        session.commit()

    assert SETTLED_FOR == timedelta(seconds=10)
    assert [item["payload"]["seconds"] for item in events(0)] == [11.0]
