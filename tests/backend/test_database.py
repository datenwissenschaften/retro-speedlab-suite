import asyncio
from concurrent.futures import ThreadPoolExecutor

import anyio.to_thread
from sqlalchemy.pool import QueuePool

from retrospeedlab.backend.database import engine


async def request_threads() -> int:
    return int(anyio.to_thread.current_default_thread_limiter().total_tokens)


async def to_thread_workers() -> int:
    await asyncio.to_thread(lambda: None)
    executor = asyncio.get_running_loop()._default_executor
    assert isinstance(executor, ThreadPoolExecutor)
    return executor._max_workers


def test_the_api_keeps_ten_connections_and_waits_ten_seconds_for_a_free_one() -> None:
    pool = engine.pool
    assert isinstance(pool, QueuePool)
    assert (pool.size(), pool.timeout(), pool._pre_ping) == (10, 10, True)


def test_every_worker_thread_gets_a_connection_and_the_event_loop_still_one_of_the_ten_kept() -> None:
    pool = engine.pool
    assert isinstance(pool, QueuePool)
    threads = anyio.run(request_threads) + asyncio.run(to_thread_workers())
    assert pool._max_overflow >= threads
