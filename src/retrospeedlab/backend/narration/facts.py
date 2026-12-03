import math
import re

from .events import DESCRIPTIONS, FASTER, LAB_FINISHED
from .moment import START_MENU, Moment

HUNDREDTHS_PER_MINUTE = 6000
HUNDREDTHS_PER_SECOND = 100
FLOAT_TOLERANCE = 1e-6
WORD_START = re.compile(r"(?<=[a-z])(?=[A-Z0-9])|(?<=[0-9])(?=[A-Z])")


def spoken(state: str) -> str:
    return WORD_START.sub(" ", state)


def clock(seconds: float) -> str:
    minutes, hundredths = divmod(math.floor(seconds * HUNDREDTHS_PER_SECOND + FLOAT_TOLERANCE), HUNDREDTHS_PER_MINUTE)
    return f"{minutes}:{hundredths / HUNDREDTHS_PER_SECOND:05.2f}"


def _run(moment: Moment) -> str:
    if moment.won:
        return f"Verified full run: {moment.game} beaten in {clock(moment.seconds)} from power-on"
    return f"Best verified run: {clock(moment.seconds)} from power-on to {spoken(moment.reached)} in {moment.level}"


def _searched(moment: Moment) -> str:
    if moment.level == START_MENU:
        return START_MENU
    return f"{spoken(moment.searching)} in {moment.level}"


def _work(moment: Moment) -> list[str]:
    if not moment.won:
        goal = [f"What the AI has to do there: {moment.goal}"] if moment.goal is not None else []
        return [f"Searching now: {_searched(moment)}", *goal]
    shortening = [
        "The game is beaten; the search now only looks for fewer frames",
        f"Shortening now: {_searched(moment)}",
    ]
    if moment.level not in moment.level_seconds:
        return shortening
    return [*shortening, f"Best time for {moment.level}: {clock(moment.level_seconds[moment.level])}"]


def _lab(previous: Moment | None, current: Moment, kind: str) -> list[str]:
    if kind == LAB_FINISHED and previous is not None and previous.lab_commit is not None:
        return [f"Claude's latest lab commit: {previous.lab_commit}"]
    if not current.lab_active:
        return []
    commit = [f"Claude's latest lab commit: {current.lab_commit}"] if current.lab_commit is not None else []
    return [f"Claude is in the lab, phase: {current.lab_phase}", *commit]


def facts(previous: Moment | None, current: Moment, kind: str) -> str:
    lines = [
        f"Game: {current.game}",
        f"Event: {DESCRIPTIONS[kind]}",
        _run(current),
        f"Levels finished: {current.finished_levels}",
        *_work(current),
    ]
    if current.stuck is not None:
        lines.append(f"Stuck at {spoken(current.stuck.state)} after {current.stuck.searches} searches")
    if kind == FASTER and previous is not None and previous.movie is not None:
        lines.append(f"Previous time to the same point: {clock(previous.movie.seconds)}")
    lines.extend(_lab(previous, current, kind))
    return "\n".join(f"- {line}" for line in lines)
