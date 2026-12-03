from datetime import UTC, datetime

import pyarrow as pa
from deltalake import write_deltalake
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import Base
from retrospeedlab.backend.lab_runs.model import LabRun
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import SOURCE_NUMBERS
from retrospeedlab.backend.main import app
from retrospeedlab.backend.reports.model import Report
from retrospeedlab.backend.tech_stack.collection import read_collection
from retrospeedlab.backend.tech_stack.lab import read_lab_analytics
from retrospeedlab.engine.collection import GAMES_COLLECTION

client = TestClient(app)


def test_the_collection_lists_the_suite_games_by_number() -> None:
    collection = read_collection(GAMES_COLLECTION)

    assert collection.title == "RetroSpeedLab24"
    assert [game.number for game in collection.games] == list(range(1, 25))


def test_the_tech_stack_is_the_one_suite_with_the_lakes_source_numbers_and_the_backends_own() -> None:
    computed = datetime(2026, 12, 1, 6, 0, tzinfo=UTC)
    number = {"metric": "open_issues", "label": "Open issues", "value": 3.0, "unit": "", "window": "now"}
    write_deltalake(
        SOURCE_NUMBERS.uri, pa.Table.from_pylist([{"source": "bugsink", **number, "computed_at": computed}])
    )
    lake.served_rows.clear()

    stack = client.get("/tech-stack").json()

    assert stack["module"] == "retro-speedlab-suite"
    assert stack["numbers"] == [{"source": "bugsink", **number, "computed_at": "2026-12-01T06:00:00Z"}]
    assert {"backend", "lab", "maintainer"} <= set(stack)


def test_lab_analytics_count_every_lab_run_once_with_or_without_a_report() -> None:
    lab_engine = create_engine("sqlite://")
    Base.metadata.create_all(lab_engine)
    with Session(lab_engine) as session:
        session.add(Report(game="comet_courier", name="2026-11-14T2007.md", headline="Faster", lines=[]))
        for game, stamp in (("comet_courier", "2026-11-14T2007"), ("blinkwisp", "2026-11-20T1335")):
            session.add(
                LabRun(
                    game=game,
                    major=2,
                    stamp=stamp,
                    outcome="notes",
                    cost_usd=2.0,
                    minutes=16.0,
                    turns=51,
                    subagents=3,
                    commits=0,
                    tool_errors=0,
                    timeline={},
                )
            )
        session.commit()

        analytics = read_lab_analytics(session)

    assert (analytics.games, analytics.lab_runs) == (2, 2)
    assert analytics.started_at == datetime(2026, 11, 14, 20, 7, tzinfo=UTC)
    assert analytics.latest_lab_run_at == datetime(2026, 11, 20, 13, 35, tzinfo=UTC)
