from sqlalchemy.pool import QueuePool

from retrospeedlab.backend.database import engine


def test_the_api_keeps_ten_connections_lends_twenty_more_and_waits_ten_seconds_for_a_free_one() -> None:
    pool = engine.pool
    assert isinstance(pool, QueuePool)
    assert (pool.size(), pool._max_overflow, pool.timeout(), pool._pre_ping) == (10, 20, 10, True)
