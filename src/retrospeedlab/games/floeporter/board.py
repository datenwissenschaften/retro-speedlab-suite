from dataclasses import dataclass

from retrospeedlab.games.floeporter.codes import (
    BLOCKED,
    CRATE,
    DOCK,
    DOWN,
    KIND_MASK,
    LEFT,
    PUSHED,
    RIGHT,
    SLIPPERY,
    THIN,
    UP,
    WALKABLE,
    WALKED,
    WATER,
)
from retrospeedlab.games.floeporter.layout import GRID, PORTER
from retrospeedlab.games.floeporter.tuning import CELLS, COLUMNS, ROWS, SLIDE_FRAMES, STEP_FRAMES
from retrospeedlab.games.shared.ram import Memory

DELTAS = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIRECTIONS = range(len(DELTAS))


@dataclass(slots=True, frozen=True)
class Step:
    outcome: int
    crate_from: int
    crate_to: int


def kind(ram: Memory, index: int) -> int:
    return ram[GRID + index] & KIND_MASK


def has_crate(ram: Memory, index: int) -> bool:
    return bool(ram[GRID + index] & CRATE)


def neighbor(index: int, direction: int) -> int | None:
    row, column = divmod(index, COLUMNS)
    row, column = row + DELTAS[direction][0], column + DELTAS[direction][1]
    return row * COLUMNS + column if 0 <= row < ROWS and 0 <= column < COLUMNS else None


def open_floor(ram: Memory, index: int | None) -> bool:
    return index is not None and kind(ram, index) in WALKABLE and not has_crate(ram, index)


def slide_end(ram: Memory, start: int, direction: int) -> int:
    spot = start
    while kind(ram, spot) in SLIPPERY:
        ahead = neighbor(spot, direction)
        if ahead is None or not open_floor(ram, ahead):
            return spot
        spot = ahead
    return spot


def push_end(ram: Memory, crate: int, direction: int) -> int | None:
    first = neighbor(crate, direction)
    if first is None or not open_floor(ram, first):
        return None
    return slide_end(ram, first, direction)


def step_to(ram: bytearray, target: int) -> None:
    here = ram[PORTER]
    ram[PORTER] = target
    if kind(ram, here) == THIN:
        ram[GRID + here] = WATER


def move(ram: bytearray, direction: int) -> Step:
    target = neighbor(ram[PORTER], direction)
    if target is None or kind(ram, target) not in WALKABLE:
        return Step(BLOCKED, 0, 0)
    if not has_crate(ram, target):
        step_to(ram, target)
        return Step(WALKED, 0, 0)
    end = push_end(ram, target, direction)
    if end is None:
        return Step(BLOCKED, 0, 0)
    ram[GRID + target] ^= CRATE
    ram[GRID + end] |= CRATE
    step_to(ram, target)
    return Step(PUSHED, target, end)


def distance(first: int, second: int) -> int:
    (first_row, first_column), (second_row, second_column) = divmod(first, COLUMNS), divmod(second, COLUMNS)
    return abs(first_row - second_row) + abs(first_column - second_column)


def lock_frames(step: Step) -> int:
    if step.outcome != PUSHED:
        return STEP_FRAMES
    return STEP_FRAMES + SLIDE_FRAMES * max(0, distance(step.crate_from, step.crate_to) - 1)


def crates(ram: Memory) -> list[int]:
    return [index for index in range(CELLS) if has_crate(ram, index)]


def solved(ram: Memory) -> bool:
    spots = crates(ram)
    return bool(spots) and all(kind(ram, index) == DOCK for index in spots)


def blocked_for_crate(ram: Memory, index: int | None) -> bool:
    return index is None or kind(ram, index) not in WALKABLE


def frozen(ram: Memory, index: int) -> bool:
    up, down = (blocked_for_crate(ram, neighbor(index, direction)) for direction in (UP, DOWN))
    left, right = (blocked_for_crate(ram, neighbor(index, direction)) for direction in (LEFT, RIGHT))
    return kind(ram, index) != DOCK and (up or down) and (left or right)


def trapped(ram: Memory) -> bool:
    here = ram[PORTER]
    for direction in DIRECTIONS:
        target = neighbor(here, direction)
        if target is None or kind(ram, target) not in WALKABLE:
            continue
        if not has_crate(ram, target) or push_end(ram, target, direction) is not None:
            return False
    return True


def walkable_reach(ram: Memory) -> set[int]:
    seen, frontier = {ram[PORTER]}, [ram[PORTER]]
    while frontier:
        here = frontier.pop()
        for direction in DIRECTIONS:
            spot = neighbor(here, direction)
            if spot is not None and spot not in seen and kind(ram, spot) in WALKABLE:
                seen.add(spot)
                frontier.append(spot)
    return seen


def abandoned(ram: Memory) -> bool:
    reach = walkable_reach(ram)
    loose = [index for index in crates(ram) if kind(ram, index) != DOCK]
    return any(all(neighbor(index, direction) not in reach for direction in DIRECTIONS) for index in loose)


def stuck(ram: Memory) -> bool:
    return trapped(ram) or abandoned(ram) or any(frozen(ram, index) for index in crates(ram))
