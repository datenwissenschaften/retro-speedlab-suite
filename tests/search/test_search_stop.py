import json
import os
import signal
import subprocess
import sys
import time

STOP_SECONDS = 30
SEARCHING = """
import json, multiprocessing, signal, sys, time
from retrospeedlab.runner.cli import stopped
from retrospeedlab.search.speedrun.run import search_pools

signal.signal(signal.SIGTERM, stopped)
with search_pools(2, 1) as (pool, polishing):
    busy = [pool.submit(time.sleep, 600) for _ in range(2)] + [polishing.submit(time.sleep, 600)]
    while len(multiprocessing.active_children()) < 3:
        time.sleep(0.1)
    # the kernel may hand SIGTERM to a pool thread: the main thread then runs the handler at its next bytecode,
    # so it naps in short sleeps, and blocking SIGTERM here makes that case happen in every run
    signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
    print(json.dumps([child.pid for child in multiprocessing.active_children()]), flush=True)
    while True:
        time.sleep(0.1)
"""


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_a_search_stopped_by_sigterm_leaves_no_worker_running() -> None:
    search = subprocess.Popen([sys.executable, "-c", SEARCHING], stdout=subprocess.PIPE, text=True)
    assert search.stdout is not None
    workers: list[int] = json.loads(search.stdout.readline())

    search.send_signal(signal.SIGTERM)
    try:
        search.wait(STOP_SECONDS)
    except subprocess.TimeoutExpired:
        search.kill()
    deadline = time.monotonic() + STOP_SECONDS
    while any(alive(pid) for pid in workers) and time.monotonic() < deadline:
        time.sleep(0.1)
    leftovers = [pid for pid in workers if alive(pid)]
    for pid in leftovers:
        os.kill(pid, signal.SIGKILL)

    assert len(workers) == 3
    assert leftovers == []
