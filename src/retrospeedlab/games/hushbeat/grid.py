from dataclasses import dataclass
from math import lcm

from retrospeedlab.games.hushbeat.codes import (
    CASE,
    EAST,
    EXIT,
    FLOOR,
    NORTH,
    PILLAR,
    RUG,
    SHADOW,
    SOLID,
    SOUTH,
    STEPS,
    WALL,
    WEST,
)
from retrospeedlab.games.hushbeat.plans import Cast, RoomPlan
from retrospeedlab.games.hushbeat.tuning import BEATS_PER_BAR, COLUMNS, ROWS

TILE_CODES = {
    "#": WALL,
    "o": PILLAR,
    "=": CASE,
    "%": SHADOW,
    ",": RUG,
    ".": FLOOR,
    "S": FLOOR,
    "$": FLOOR,
    "*": FLOOR,
    "E": EXIT,
}
FLOOR_ANCHORS = "0123456789"
PEDESTAL_ANCHORS = "abcdefghij"
MOVES = {"R": EAST, "L": WEST, "U": NORTH, "D": SOUTH}
TURNS = {"r": EAST, "l": WEST, "u": NORTH, "d": SOUTH}
WAIT = "."
LASER_ON = "X"
MAX_LOOT = 8


@dataclass(slots=True, frozen=True)
class Patrol:
    steps: tuple[tuple[int, int], ...]
    sight: int


@dataclass(slots=True, frozen=True)
class Sweep:
    centers: tuple[int, ...]
    reach: int


@dataclass(slots=True, frozen=True)
class Beam:
    cells: tuple[int, ...]
    direction: int
    pattern: tuple[bool, ...]


@dataclass(slots=True, frozen=True)
class Eye:
    cell: int
    turns: tuple[int, ...]
    sight: int


@dataclass(slots=True, frozen=True)
class Watchers:
    patrols: tuple[Patrol, ...]
    sweeps: tuple[Sweep, ...]
    beams: tuple[Beam, ...]
    eyes: tuple[Eye, ...]
    period: int


@dataclass(slots=True, frozen=True)
class Room:
    name: str
    tiles: tuple[int, ...]
    start: int
    exit: int
    loot: tuple[int, ...]
    prize: int
    casts: tuple[Watchers, ...]
    caged: bool


def neighbor(cell: int, direction: int) -> int | None:
    column, row = cell % COLUMNS + STEPS[direction][0], cell // COLUMNS + STEPS[direction][1]
    if not (0 <= column < COLUMNS and 0 <= row < ROWS):
        return None
    return row * COLUMNS + column


def tile_code(mark: str) -> int:
    if mark in FLOOR_ANCHORS:
        return FLOOR
    if mark in PEDESTAL_ANCHORS:
        return PILLAR
    if mark not in TILE_CODES:
        raise ValueError(f"Unknown room mark {mark!r}")
    return TILE_CODES[mark]


def marked(plan: RoomPlan, mark: str) -> list[int]:
    return [
        row * COLUMNS + column for row, line in enumerate(plan.rows) for column, each in enumerate(line) if each == mark
    ]


def only(plan: RoomPlan, mark: str) -> int:
    cells = marked(plan, mark)
    if len(cells) != 1:
        raise ValueError(f"{plan.name} needs exactly one {mark!r}, not {len(cells)}")
    return cells[0]


def stepped(cell: int, direction: int, plan: RoomPlan) -> int:
    target = neighbor(cell, direction)
    if target is None:
        raise ValueError(f"A route in {plan.name} walks off the grid at cell {cell}")
    return target


def patrol(plan: RoomPlan, tiles: tuple[int, ...], anchor: str, facing: str, route: str, sight: int) -> Patrol:
    cell, heading = only(plan, anchor), MOVES[facing]
    steps = [(cell, heading)]
    for mark in route:
        if mark in MOVES:
            heading = MOVES[mark]
            cell = stepped(cell, heading, plan)
            if tiles[cell] in SOLID or tiles[cell] == EXIT:
                raise ValueError(f"Guard {anchor} of {plan.name} walks into a solid tile at cell {cell}")
        elif mark in TURNS:
            heading = TURNS[mark]
        elif mark != WAIT:
            raise ValueError(f"Unknown route mark {mark!r} in {plan.name}")
        steps.append((cell, heading))
    if steps[-1][0] != steps[0][0]:
        raise ValueError(f"Guard {anchor} of {plan.name} does not walk back to where it starts")
    return Patrol(tuple(steps[:-1]), sight)


def sweep(plan: RoomPlan, anchor: str, route: str, reach: int) -> Sweep:
    cell = only(plan, anchor)
    centers = [cell]
    for mark in route:
        if mark != WAIT:
            cell = stepped(cell, MOVES[mark], plan)
        centers.append(cell)
    if centers[-1] != centers[0]:
        raise ValueError(f"Lamp {anchor} of {plan.name} does not sweep back to where it starts")
    return Sweep(tuple(centers[:-1]), reach)


def beam(plan: RoomPlan, tiles: tuple[int, ...], anchor: str, direction: str, length: int, pattern: str) -> Beam:
    cells = [only(plan, anchor)]
    for _ in range(length - 1):
        cells.append(stepped(cells[-1], MOVES[direction], plan))
    if any(tiles[cell] in SOLID for cell in cells):
        raise ValueError(f"Laser {anchor} of {plan.name} runs through a solid tile")
    return Beam(tuple(cells), MOVES[direction], tuple(mark == LASER_ON for mark in pattern))


def watchers(plan: RoomPlan, tiles: tuple[int, ...], cast: Cast) -> Watchers:
    patrols = tuple(patrol(plan, tiles, g.anchor, g.facing, g.route, g.sight) for g in cast.guards)
    sweeps = tuple(sweep(plan, lamp.anchor, lamp.route, lamp.reach) for lamp in cast.lamps)
    beams = tuple(beam(plan, tiles, ray.anchor, ray.direction, ray.length, ray.pattern) for ray in cast.lasers)
    eyes = tuple(
        Eye(only(plan, eye.anchor), tuple(MOVES[turn] for turn in eye.turns), eye.sight) for eye in cast.cameras
    )
    lengths = [len(p.steps) for p in patrols] + [len(s.centers) for s in sweeps]
    lengths += [len(b.pattern) for b in beams] + [len(e.turns) for e in eyes]
    return Watchers(patrols, sweeps, beams, eyes, lcm(BEATS_PER_BAR, *lengths))


def compile_room(plan: RoomPlan) -> Room:
    if len(plan.rows) != ROWS or any(len(line) != COLUMNS for line in plan.rows):
        raise ValueError(f"A room is {COLUMNS}x{ROWS} tiles: {plan.name}")
    tiles = tuple(tile_code(mark) for line in plan.rows for mark in line)
    loot = sorted(marked(plan, "$") + marked(plan, "*"))
    if len(loot) > MAX_LOOT:
        raise ValueError(f"{plan.name} holds {len(loot)} loot of at most {MAX_LOOT}")
    casts = tuple(watchers(plan, tiles, cast) for cast in plan.casts)
    if not casts:
        raise ValueError(f"{plan.name} has no cast")
    return Room(plan.name, tiles, only(plan, "S"), only(plan, "E"), tuple(loot), only(plan, "*"), casts, plan.caged)


def hides(room: Room, cell: int) -> bool:
    return room.tiles[cell] == SHADOW
