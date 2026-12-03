from dataclasses import replace
from functools import cache
from pathlib import Path

import numpy as np

from retrospeedlab.search.environment.factory import make_environment
from retrospeedlab.search.environment.wrapper import state_class
from retrospeedlab.search.knowledge import knowledge_path, load_knowledge
from retrospeedlab.search.policy.prior import POLICY_FILE, PolicyPrior
from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun.archives import Archives
from retrospeedlab.search.speedrun.attempt import Attempt, attempted
from retrospeedlab.search.speedrun.beam import BEAM_MODE, beam_search
from retrospeedlab.search.speedrun.explore import search_segment
from retrospeedlab.search.speedrun.live import BEAM_SCOUT, VISION_SCOUT, WorkerLive
from retrospeedlab.search.speedrun.paths import archives_dir, tas_dir
from retrospeedlab.search.speedrun.preferences import Preferences
from retrospeedlab.search.speedrun.prior import PRIOR_FILE, ActionPrior
from retrospeedlab.search.speedrun.runner import SegmentRunner, Start
from retrospeedlab.search.speedrun.search import Crossing, Searched, shave
from retrospeedlab.search.speedrun.strategies import WALK
from retrospeedlab.search.speedrun.vision import VISION_MODE, vision_search
from retrospeedlab.search.workflow.wrapper import WrapperClass


@cache
def worker_runner(wrapper: WrapperClass, config: Path) -> SegmentRunner:
    return SegmentRunner(make_environment(wrapper, load_config(config)))


@cache
def worker_preferences(config: Path) -> Preferences:
    output = tas_dir(load_config(config))
    return Preferences(ActionPrior(output / PRIOR_FILE), PolicyPrior(output / POLICY_FILE))


@cache
def worker_archives(config: Path) -> Archives:
    settings = load_config(config)
    return Archives(archives_dir(settings), settings.speedrun.scouts + settings.speedrun.polishers)


def segment_search(
    wrapper: WrapperClass,
    config: Path,
    start: Start,
    bound: int,
    seed: int,
    seconds: float,
    live: Path | None,
    role: str,
) -> Searched:
    watched = None if live is None else WorkerLive(live, seed, role, WALK)
    runner, preferences = worker_runner(wrapper, config), worker_preferences(config)
    return search_segment(runner, start, bound, seed, seconds, watched, preferences, worker_archives(config))


def explore(
    wrapper: WrapperClass,
    config: Path,
    start: Start,
    bound: int,
    seed: int,
    seconds: float,
    live: Path | None,
    role: str,
) -> Attempt:
    return attempted(
        start, seed, role, lambda: segment_search(wrapper, config, start, bound, seed, seconds, live, role)
    )


def polish(wrapper: WrapperClass, config: Path, start: Start, crossing: Crossing, seconds: float) -> Crossing:
    return shave(worker_runner(wrapper, config), start, crossing, seconds)


def beam(wrapper: WrapperClass, config: Path, start: Start, seed: int, seconds: float, live: Path | None) -> Attempt:
    watched = None if live is None else WorkerLive(live, seed, BEAM_SCOUT, BEAM_MODE)
    runner = worker_runner(wrapper, config)
    return attempted(start, seed, BEAM_SCOUT, lambda: beam_search(runner, start, seconds, watched))


def vision(wrapper: WrapperClass, config: Path, start: Start, seed: int, live: Path | None) -> Attempt:
    runner = worker_runner(wrapper, config)
    watched = None if live is None else WorkerLive(live, seed, VISION_SCOUT, VISION_MODE)
    goal = state_class(runner.wrapper.state_classes, start.state).goal
    return attempted(
        start, seed, VISION_SCOUT, lambda: vision_search(runner, start, goal, worker_notes(config), watched)
    )


@cache
def worker_notes(config: Path) -> str:
    knowledge = load_knowledge(knowledge_path(config.parent))
    return "\n".join(f"- {mechanic.title}: {mechanic.text}" for mechanic in knowledge.mechanics)


def explore_tail(
    wrapper: WrapperClass,
    config: Path,
    start: Start,
    head: list[list[int]],
    bound: int,
    seed: int,
    seconds: float,
    live: Path | None,
    role: str,
) -> Attempt:
    return attempted(
        start, seed, role, lambda: tail_search(wrapper, config, start, head, bound, seed, seconds, live, role)
    )


def tail_search(
    wrapper: WrapperClass,
    config: Path,
    start: Start,
    head: list[list[int]],
    bound: int,
    seed: int,
    seconds: float,
    live: Path | None,
    role: str,
) -> Searched:
    runner = worker_runner(wrapper, config)
    runner.restore(start)
    for buttons in head:
        runner.press(np.asarray(buttons, dtype=np.int8))
    cut = runner.here(start.state)
    searched = segment_search(wrapper, config, cut, bound, seed, seconds, live, role)
    if not head:
        return searched
    played = np.asarray(head, dtype=np.int8)
    return Searched(
        [replace(crossing, pressed=np.concatenate([played, crossing.pressed])) for crossing in searched.crossings],
        None,
    )
