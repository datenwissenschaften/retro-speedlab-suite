from math import isqrt

from retrospeedlab.games.saltskid.codes import COUNTDOWN, RACE, ROCK, TITLE
from retrospeedlab.games.saltskid.geometry import beside, heading
from retrospeedlab.games.saltskid.handling import RIGHT_DRIFT
from retrospeedlab.games.saltskid.layout import MODE, MODE_TIMER
from retrospeedlab.games.saltskid.rivals import rival_views
from retrospeedlab.games.saltskid.skiff import Skiff, load_skiff
from retrospeedlab.games.saltskid.stage import course_of, field_now, track_now
from retrospeedlab.games.saltskid.terrain import kind_at
from retrospeedlab.games.saltskid.trig import angle_of, cosine, scaled, sine, wrapped
from retrospeedlab.games.saltskid.tuning import START_WINDOW

LOOK_NODES = 3
LOOK_SPEED = 120
DEAD_ZONE = 900
BEND_NEAR, BEND_FAR = 2, 12
DRIFT_BEND = 8000
RELEASE_BEND = 4000
DRIFT_SPEED = 380
TIGHTEN = 1500
WIDEN = 1500
BAIL = 5000
OFFSETS = (0, -6, 6, -12, 12, -16, 16)
SAMPLE_STEP = 4
ROCK_MARGIN = 7
RIVAL_CLEARANCE = 13
WIDTH_MARGIN = 7
ROCK_LOOK = 56

Point = tuple[int, int]


def bend_ahead(ram: bytearray, skiff: Skiff) -> int:
    track = track_now(ram)
    return wrapped(heading(track, skiff.node + BEND_FAR) - heading(track, skiff.node + BEND_NEAR))


def rock_at(ram: bytearray, x: int, y: int) -> bool:
    field = field_now(ram)
    reach = (-ROCK_MARGIN, 0, ROCK_MARGIN)
    return any(kind_at(field, x + dx, y + dy) == ROCK for dx in reach for dy in reach)


def free_length(ram: bytearray, start: Point, end: Point) -> int:
    length = max(1, isqrt((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2))
    for step in range(SAMPLE_STEP, length + 1, SAMPLE_STEP):
        if rock_at(
            ram, start[0] + (end[0] - start[0]) * step // length, start[1] + (end[1] - start[1]) * step // length
        ):
            return step
    return length + SAMPLE_STEP


def clear_of_rocks(ram: bytearray, start: Point, end: Point) -> bool:
    return free_length(ram, start, end) > isqrt((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2)


def clear_of_rivals(ram: bytearray, start: Point, end: Point) -> bool:
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = max(1, dx * dx + dy * dy)
    for view in rival_views(ram):
        along = max(0, min(length, (view.x - start[0]) * dx + (view.y - start[1]) * dy))
        x, y = start[0] + dx * along // length, start[1] + dy * along // length
        if (view.x - x) ** 2 + (view.y - y) ** 2 < RIVAL_CLEARANCE**2 and along:
            return False
    return True


def aim_point(ram: bytearray, skiff: Skiff) -> Point:
    track, course = track_now(ram), course_of(ram)
    ahead = skiff.node + LOOK_NODES + skiff.speed // LOOK_SPEED
    reach = course.half_width - WIDTH_MARGIN
    start = (skiff.px, skiff.py)
    candidates = [beside(track, ahead, max(-reach, min(reach, offset))) for offset in OFFSETS]
    for point in candidates:
        if clear_of_rocks(ram, start, point) and clear_of_rivals(ram, start, point):
            return point
    return max(candidates, key=lambda point: free_length(ram, start, point))


def rocky_ahead(ram: bytearray, skiff: Skiff) -> bool:
    for reach in range(SAMPLE_STEP, ROCK_LOOK, SAMPLE_STEP):
        x = skiff.px + scaled(cosine(skiff.travel), reach)
        y = skiff.py + scaled(sine(skiff.travel), reach)
        if rock_at(ram, x, y):
            return True
    return False


def drift_names(pull: int, inward: int) -> list[str]:
    if pull > TIGHTEN:
        return ["RIGHT" if inward > 0 else "LEFT"]
    if pull < -WIDEN:
        return ["LEFT" if inward > 0 else "RIGHT"]
    return []


def grip_names(error: int) -> list[str]:
    if error > DEAD_ZONE:
        return ["RIGHT"]
    if error < -DEAD_ZONE:
        return ["LEFT"]
    return []


def racing(ram: bytearray) -> str:
    skiff = load_skiff(ram)
    x, y = aim_point(ram, skiff)
    desired = angle_of(x - skiff.px, y - skiff.py)
    bend = bend_ahead(ram, skiff)
    inward = 1 if skiff.drifting == RIGHT_DRIFT else -1
    pull = wrapped(desired - skiff.travel) * inward
    rocky = rocky_ahead(ram, skiff)
    if skiff.drifting and bend * inward > RELEASE_BEND and pull > -BAIL and not rocky:
        return "+".join(["A", "B", *drift_names(pull, inward)])
    if not skiff.drifting and abs(bend) > DRIFT_BEND and skiff.speed > DRIFT_SPEED and not rocky:
        return "+".join(["A", "B", "RIGHT" if bend > 0 else "LEFT"])
    return "+".join(["A", *grip_names(wrapped(desired - skiff.heading))])


def driver(ram: bytearray) -> str:
    mode = ram[MODE]
    if mode == TITLE:
        return "START"
    if mode == COUNTDOWN:
        return "A" if ram[MODE_TIMER] < START_WINDOW else ""
    return racing(ram) if mode == RACE else ""
