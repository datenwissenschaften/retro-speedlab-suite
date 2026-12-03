import fcntl
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from loguru import logger

from retrospeedlab.runner.lab.choice import SECONDS_PER_HOUR, game_searches, stagnant_game
from retrospeedlab.runner.lab.limits import PAUSE_FILE, UsageLimit, paused_until
from retrospeedlab.runner.lab.run import LabRequest, run_lab, skip_window
from retrospeedlab.runner.lab.workspace import workspace
from retrospeedlab.runner.rotation import best_runs_until_next_turn
from retrospeedlab.runner.settings import RunnerSettings

LOCK_FILE = "lock"
BY_HAND = "It was started by hand."


@contextmanager
def lab_lock(settings: RunnerSettings) -> Iterator[bool]:
    path = workspace(settings.working) / LOCK_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        yield True


def stagnant_request(settings: RunnerSettings) -> LabRequest | None:
    stagnant = stagnant_game(game_searches(settings, time.time()), settings.lab.stagnant_hours)
    if stagnant is None:
        return None
    hours = stagnant.stagnant_seconds / SECONDS_PER_HOUR
    stuck = "" if stagnant.stuck is None else f", stuck in {stagnant.stuck.state} since {stagnant.stuck.since}"
    reason = f"The search found no new part, record or frame in its last {hours:.1f} hours of searching{stuck}."
    return LabRequest(stagnant.slug, reason)


def start_lab(settings: RunnerSettings) -> None:
    with lab_lock(settings) as free:
        if not free:
            logger.info("No lab run: one is running")
            return
        if (until := paused_until(workspace(settings.working) / PAUSE_FILE, datetime.now(UTC))) is not None:
            skip_window(settings, UsageLimit(until))
            return
        request = stagnant_request(settings)
        if request is None:
            hours = settings.lab.stagnant_hours
            logger.info(f"No lab run needed: every search progressed in its last {hours} hours, so best runs are on")
            best_runs_until_next_turn(settings)
            return
        run_lab(settings, request)


def start_lab_on(settings: RunnerSettings, slug: str) -> None:
    with lab_lock(settings) as free:
        if not free:
            raise RuntimeError("A lab run is running")
        run_lab(settings, LabRequest(slug, BY_HAND))
