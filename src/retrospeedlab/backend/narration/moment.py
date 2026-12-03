from dataclasses import dataclass, replace
from datetime import datetime

from ..live.speedrun import Movie, Speedrun, Stuck

SPEEDRUN = "speedrun"
MILESTONES = "milestones"
LAB_RUN = "lab_run"
IDLE_LAB = {"active": False}


@dataclass(slots=True, frozen=True)
class Moment:
    slug: str
    game: str
    version: str
    collection: str
    category: str
    seconds: float
    movie: Movie | None
    reached: str
    level: str
    levels: list[str]
    finished_levels: int
    level_seconds: dict[str, float]
    won: bool
    searching: str
    goal: str | None
    stuck: Stuck | None
    lab_active: bool
    lab_phase: str | None
    lab_commit: str | None
    milestones: list[dict[str, str]]
    updated_at: datetime


def _lab_commit(lab: dict) -> str | None:
    subjects = [
        subject
        for agent in lab["agents"].values()
        if agent["changes"] is not None
        for subject in agent["changes"]["subjects"]
    ]
    return subjects[0] if subjects else None


OPENING = "the opening"
START_MENU = "the start menu"
MIN_SAVED_SECONDS = 1.0


def level_of(speedrun: Speedrun, state: str) -> str:
    if state == speedrun.opening:
        return START_MENU
    return next((level.name for level in speedrun.levels if state in level.states), OPENING)


def level_records(previous: Moment, current: Moment) -> list[str]:
    before = previous.level_seconds
    return [
        level
        for level, seconds in current.level_seconds.items()
        if level not in before or before[level] - seconds >= MIN_SAVED_SECONDS
    ]


def focus(moment: Moment) -> tuple[bool, str]:
    return moment.won, moment.level


def last_shown(previous: Moment | None, current: Moment) -> Moment:
    if current.movie is not None or previous is None:
        return current
    return replace(current, movie=previous.movie)


def read_moment(speedrun: Speedrun, metadata: dict) -> Moment:
    lab = metadata[LAB_RUN] if LAB_RUN in metadata else IDLE_LAB
    levels = [level.name for level in speedrun.levels]
    finished = len({split.level for split in speedrun.splits} & set(levels))
    return Moment(
        slug=speedrun.game.id,
        game=speedrun.game.title,
        version=speedrun.game.version,
        collection=speedrun.game.collection,
        category=speedrun.game.category,
        seconds=speedrun.timing.power_on_seconds,
        movie=speedrun.movie,
        reached=speedrun.reached,
        level=level_of(speedrun, speedrun.searching),
        levels=levels,
        finished_levels=finished,
        level_seconds={split.level: split.level_seconds for split in speedrun.splits if split.level in levels},
        won=speedrun.won,
        searching=speedrun.searching,
        goal=speedrun.goals[speedrun.searching] if speedrun.searching in speedrun.goals else None,
        stuck=speedrun.stuck,
        lab_active=lab["active"],
        lab_phase=lab["phase"] if lab["active"] else None,
        lab_commit=_lab_commit(lab) if lab["active"] else None,
        milestones=metadata[SPEEDRUN][MILESTONES],
        updated_at=speedrun.updated_at,
    )
