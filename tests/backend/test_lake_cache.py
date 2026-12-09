import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
from cachetools import TTLCache

from retrospeedlab.backend.lakehouse import lake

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
