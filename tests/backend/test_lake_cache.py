import sys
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
    monkeypatch.setattr(lake, "DeltaTable", bad_gateway)
    response = TestClient(app).get("/highscores")

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.headers["Retry-After"] == str(lake.SERVED_SECONDS)
