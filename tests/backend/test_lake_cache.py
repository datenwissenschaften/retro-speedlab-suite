import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import pytest
from cachetools import TTLCache
from fastapi import status
from fastapi.testclient import TestClient

from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.main import app

TABLES = [lake.LakeTable("gold", f"table_{number}") for number in range(8)]
READS = 4000
THREADS = 8
UNREACHABLE_SECONDS = 1


def test_concurrent_reads_of_expiring_tables_never_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(lake, "served_rows", TTLCache(maxsize=lake.TABLES, ttl=0))
    monkeypatch.setattr(lake, "loaded", lambda table: [{"name": table.name}])
    switching = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        with ThreadPoolExecutor(THREADS) as pool:
            found = list(pool.map(lake.rows, TABLES * (READS // len(TABLES))))
    finally:
        sys.setswitchinterval(switching)
    assert len(found) == READS


def test_an_unreadable_lake_answers_503_and_the_client_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    def bad_gateway(uri: str, storage_options: dict[str, str]) -> None:
        raise OSError("Kernel error -> Generic S3 error: 502 Bad Gateway")

    lake.served_rows.clear()
    monkeypatch.setattr(lake, "kept_rows", {})
    monkeypatch.setattr(lake, "DeltaTable", bad_gateway)
    response = TestClient(app).get("/highscores")

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.headers["Retry-After"] == str(lake.SERVED_SECONDS)


def flaky_lake(found: list[lake.Row]) -> Callable[[lake.LakeTable], list[lake.Row]]:
    reads = iter([found])

    def load(table: lake.LakeTable) -> list[lake.Row]:
        for rows in reads:
            return rows
        raise lake.LakeUnavailable(f"The lake cannot read {table.full_name}: 502 Bad Gateway")

    return load


def test_a_lake_outage_serves_the_last_rows_a_served_table_read(monkeypatch: pytest.MonkeyPatch) -> None:
    board = [{"game": "tidepool", "frames": 1200}]
    monkeypatch.setattr(lake, "served_rows", TTLCache(maxsize=lake.TABLES, ttl=0))
    monkeypatch.setattr(lake, "kept_rows", {})
    monkeypatch.setattr(lake, "loaded", flaky_lake(board))

    assert [lake.rows(lake.HIGHSCORES), lake.rows(lake.HIGHSCORES)] == [board, board]


def test_a_lake_outage_never_serves_stale_live_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(lake, "live_rows", TTLCache(maxsize=lake.TABLES, ttl=0))
    monkeypatch.setattr(lake, "kept_rows", {})
    monkeypatch.setattr(lake, "loaded", flaky_lake([{"game": "tidepool"}]))
    lake.rows(lake.LIVE_RUN)

    with pytest.raises(lake.LakeUnavailable):
        lake.rows(lake.LIVE_RUN)


def test_an_unreachable_lake_fails_within_seconds() -> None:
    started = time.monotonic()
    with pytest.raises(OSError):
        lake.DeltaTable("s3://retro-speedlab-lake/silver/highscores", storage_options=lake.LAKE_STORAGE)

    assert time.monotonic() - started < UNREACHABLE_SECONDS


def test_a_lake_outage_serves_the_last_rows_without_asking_the_lake_again(monkeypatch: pytest.MonkeyPatch) -> None:
    board = [{"game": "tidepool", "frames": 1200}]
    load = flaky_lake(board)
    reads: list[lake.LakeTable] = []

    def counted(table: lake.LakeTable) -> list[lake.Row]:
        reads.append(table)
        return load(table)

    lake.served_rows.clear()
    monkeypatch.setattr(lake, "kept_rows", {})
    monkeypatch.setattr(lake, "loaded", counted)
    lake.rows(lake.HIGHSCORES)
    lake.served_rows.clear()

    assert [lake.rows(lake.HIGHSCORES), lake.rows(lake.HIGHSCORES)] == [board, board]
    assert len(reads) == 2
