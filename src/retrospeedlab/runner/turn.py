import os
import signal
import subprocess
import time
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import IO

from loguru import logger

STOP_SECONDS = 20.0
POLL_SECONDS = 5.0


def take_turn(
    commands: dict[str, list[str]],
    environment: dict[str, str],
    seconds: float,
    restarts: int,
    crash_loop: Callable[[str, int], None],
) -> None:
    deadline = time.monotonic() + seconds
    searches = {slug: launch(command, environment) for slug, command in commands.items()}
    stops = dict.fromkeys(commands, 0)
    try:
        while (left := deadline - time.monotonic()) > 0:
            for slug in [slug for slug, search in searches.items() if search.poll() is not None]:
                stopped = searches.pop(slug)
                stop(stopped)
                stops[slug] += 1
                if stops[slug] > restarts:
                    crash_loop(slug, stopped.returncode)
                    continue
                logger.warning(f"The {slug} search stopped with exit code {stopped.returncode} and restarts alone")
                searches[slug] = launch(commands[slug], environment)
            time.sleep(min(POLL_SECONDS, left))
    finally:
        for search in searches.values():
            stop(search)


def launch(command: list[str], environment: dict[str, str]) -> subprocess.Popen[bytes]:
    return subprocess.Popen(command, env=environment, start_new_session=True)


def run_until(
    command: list[str], environment: dict[str, str], cwd: Path, output: IO[bytes], seconds: float
) -> int | None:
    process = subprocess.Popen(
        command, env=environment, cwd=cwd, stdout=output, stderr=subprocess.STDOUT, start_new_session=True
    )
    try:
        return process.wait(seconds)
    except subprocess.TimeoutExpired:
        return None
    finally:
        stop(process)


def stop(process: subprocess.Popen[bytes]) -> None:
    signal_group(process.pid, signal.SIGTERM)
    with suppress(subprocess.TimeoutExpired):
        process.wait(STOP_SECONDS)
    signal_group(process.pid, signal.SIGKILL)
    process.wait()


def signal_group(leader: int, number: signal.Signals) -> None:
    with suppress(ProcessLookupError):
        os.killpg(leader, number)
