from math import sqrt

from retrospeedlab.games.cinderhook.anchors import broken, point_of
from retrospeedlab.games.cinderhook.codes import NO_ANCHOR
from retrospeedlab.games.cinderhook.layout import FACING, WICK
from retrospeedlab.games.cinderhook.motion import hero_pixel
from retrospeedlab.games.cinderhook.solids import clear_line
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.tuning import AIM_CONE, AIM_LEVEL, AIM_LOW, AIM_STEEP, AIM_UP, SUBPIXELS
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP
from retrospeedlab.games.shared.ram import Memory, word

MIN_REACH = 14
SWAY_MARGIN = 64
DISTANCE_WEIGHT = 0.3


def aim_vector(held: int, facing_left: bool) -> tuple[float, float]:
    side = -1.0 if facing_left else 1.0
    if held & UP:
        base = AIM_STEEP if held & (LEFT | RIGHT) else AIM_UP
    elif held & DOWN:
        base = AIM_LOW
    else:
        base = AIM_LEVEL
    return base[0] * side, base[1]


def reach(ram: Memory) -> int:
    return word(ram, WICK) // SUBPIXELS


def candidate_score(ram: Memory, course: Course, index: int, aim: tuple[float, float]) -> float | None:
    if broken(ram, course, index):
        return None
    hero = hero_pixel(ram)
    anchor = point_of(ram, course, index)
    dx, dy = anchor[0] - hero[0], anchor[1] - hero[1]
    distance = sqrt(dx * dx + dy * dy)
    if distance < MIN_REACH or distance > reach(ram):
        return None
    facing = (dx * aim[0] + dy * aim[1]) / distance
    if facing < AIM_CONE:
        return None
    return facing - distance / reach(ram) * DISTANCE_WEIGHT


def pick_target(ram: Memory, course: Course, held: int) -> int:
    aim = aim_vector(held, bool(ram[FACING]))
    best, best_score = NO_ANCHOR, 0.0
    hero = hero_pixel(ram)
    for index in course.nearby(hero[0], reach(ram) + SWAY_MARGIN):
        score = candidate_score(ram, course, index, aim)
        if score is None or (best != NO_ANCHOR and score <= best_score):
            continue
        if clear_line(course, hero, point_of(ram, course, index)):
            best, best_score = index, score
    return best
