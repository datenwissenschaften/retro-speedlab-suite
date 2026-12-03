from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass

from retrospeedlab.games.sumspire.codes import FLIER, HOPPER, LARGE, SITTER, WALKER, WARDEN
from retrospeedlab.games.sumspire.floors import CRUMBLE, LEDGE, SOLID, SPIKE, SPRING, Floor, Tower
from retrospeedlab.games.sumspire.hero import size_for
from retrospeedlab.games.sumspire.tuning import COLUMNS, ROWS

Cell = tuple[int, int]
REACH = (4, 3, 2)
HOP_ACROSS = 2
WALLS = (SOLID, SPRING, CRUMBLE)
SUPPORTS = (SOLID, SPRING, CRUMBLE, LEDGE)
STATIC = (SITTER, HOPPER, WARDEN)
WARDEN_SPAN = 1
SIDES = (-1, 1)


@dataclass(slots=True, frozen=True)
class Meal:
    kind: int
    value: int
    body: frozenset[Cell]
    cells: frozenset[Cell]


def tile(floor: Floor, column: int, row: int) -> int:
    if not (0 <= column < COLUMNS and 0 <= row < ROWS):
        return SOLID
    return floor.kinds[row * COLUMNS + column]


def standable(floor: Floor, size: int, cell: Cell) -> bool:
    column, row = cell
    here, below, above = tile(floor, column, row), tile(floor, column, row + 1), tile(floor, column, row - 1)
    return here not in WALLS and here != SPIKE and below in SUPPORTS and (size != LARGE or above not in WALLS)


def landing(floor: Floor, column: int, row: int) -> Cell | None:
    for depth in range(row, ROWS - 1):
        if tile(floor, column, depth) in WALLS:
            return None
        if tile(floor, column, depth + 1) in SUPPORTS:
            return column, depth
    return None


def walks(floor: Floor, cell: Cell, hurdles: set[Cell]) -> Iterator[Cell]:
    column, row = cell
    for side in SIDES:
        for step in range(1, HOP_ACROSS + 2):
            target = column + side * step
            if tile(floor, target, row) in WALLS:
                break
            if tile(floor, target, row) != SPIKE and (target, row) not in hurdles:
                found = landing(floor, target, row)
                if found is not None:
                    yield found
                if found == (target, row):
                    break
            if tile(floor, target, row - 1) in WALLS:
                break


def climbs(floor: Floor, size: int, cell: Cell) -> Iterator[Cell]:
    column, row = cell
    for rise in range(1, REACH[size] + 1):
        for target_column in (column - 1, column, column + 1):
            path = [(near, depth) for near in {column, target_column} for depth in range(row - rise, row)]
            if any(tile(floor, *spot) in WALLS for spot in path):
                continue
            yield target_column, row - rise


def crashes(floor: Floor, size: int, cell: Cell) -> Iterator[Cell]:
    column, row = cell
    if size != LARGE or tile(floor, column, row + 1) != CRUMBLE:
        return
    if all(tile(floor, column + side, row + 1) != CRUMBLE for side in SIDES):
        return
    found = landing(floor, column, row + 2)
    if found is not None:
        yield found


def reachable(floor: Floor, size: int, start: Cell, threats: list[Meal]) -> set[Cell]:
    blocked = {cell for meal in threats for cell in meal.body}
    hurdles = {cell for meal in threats if len(meal.body) == 1 for cell in meal.body}
    seen, queue = {start}, deque([start])
    while queue:
        cell = queue.popleft()
        for target in (*walks(floor, cell, hurdles), *climbs(floor, size, cell), *crashes(floor, size, cell)):
            if target not in seen and target not in blocked and standable(floor, size, target):
                seen.add(target)
                queue.append(target)
    return seen


def run_of(floor: Floor, column: int, row: int, open_tile: bool) -> list[int]:
    def fits(near: int) -> bool:
        return tile(floor, near, row) not in WALLS and (open_tile or tile(floor, near, row + 1) in SUPPORTS)

    left, right = column, column
    while fits(left - 1):
        left -= 1
    while fits(right + 1):
        right += 1
    return list(range(left, right + 1))


def meal_of(floor: Floor, kind: int, column: int, row: int, value: int) -> Meal:
    if kind in STATIC:
        span = WARDEN_SPAN if kind == WARDEN else 0
        body = frozenset((near, row) for near in range(column - span, column + span + 1))
        beside = {(near, row) for near in (column - span - 1, column + span + 1)}
        return Meal(kind, value, body, frozenset(beside))
    if kind == WALKER:
        return Meal(kind, value, frozenset(), frozenset((near, row) for near in run_of(floor, column, row, False)))
    if kind == FLIER:
        return Meal(kind, value, frozenset(), frozenset((near, row + 1) for near in run_of(floor, column, row, True)))
    raise ValueError(f"Endless levels never place foe kind {kind}")


def meals_of(floor: Floor) -> list[Meal]:
    return [meal_of(floor, kind, column, row, value) for kind, column, row, value in floor.foes]


def solvable(tower: Tower) -> bool:
    floor = tower.floors[0]
    if floor.door is None:
        raise ValueError(f"{floor.label} has no door")
    power, remaining, position = tower.start_power, meals_of(floor), floor.start
    size = size_for(tower, power)
    while True:
        threats = [meal for meal in remaining if meal.value >= power]
        area = reachable(floor, size, position, threats)
        if all(meal.kind != WARDEN for meal in remaining) and floor.door in area:
            return True
        options = [meal for meal in remaining if meal.value < power and (meal.cells | meal.body) & area]
        if not options:
            return False
        meal = min(options, key=lambda option: option.value)
        position = min((meal.cells | meal.body) & area)
        power += meal.value
        size = max(size, size_for(tower, power))
        remaining.remove(meal)
