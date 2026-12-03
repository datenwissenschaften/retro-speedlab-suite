import random
import time

from retrospeedlab.search.speedrun.archives import Archives
from retrospeedlab.search.speedrun.exploration import Exploration
from retrospeedlab.search.speedrun.live import WorkerLive
from retrospeedlab.search.speedrun.preferences import Preferences
from retrospeedlab.search.speedrun.runner import SegmentRunner, Start
from retrospeedlab.search.speedrun.search import Searched
from retrospeedlab.search.speedrun.strategies import frontier, walk
from retrospeedlab.search.speedrun.tree import tree

STRATEGIES = (walk, frontier, tree)
SHARES = (0.6, 0.2, 0.2)


def search_segment(
    runner: SegmentRunner,
    start: Start,
    bound: int,
    seed: int,
    seconds: float,
    live: WorkerLive | None,
    preferences: Preferences,
    archives: Archives,
) -> Searched:
    rng = random.Random(seed)
    archive = archives.resumed(runner, start, bound)
    exploration = Exploration(runner, start, bound, time.monotonic() + seconds, live, preferences, archive)
    spent = [0.0] * len(STRATEGIES)
    while exploration.running():
        turn = min(range(len(STRATEGIES)), key=lambda index: spent[index] / SHARES[index])
        if live is not None:
            live.mode = STRATEGIES[turn].__name__
        began = time.monotonic()
        STRATEGIES[turn](exploration, rng)
        spent[turn] += time.monotonic() - began
    archives.keep(start, bound, exploration.kept())
    return exploration.searched()
