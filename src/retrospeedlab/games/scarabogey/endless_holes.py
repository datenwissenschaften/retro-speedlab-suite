from functools import lru_cache

from retrospeedlab.games.scarabogey.dice import Dice, dice_for
from retrospeedlab.games.scarabogey.hole import Hole, parse_hole
from retrospeedlab.games.scarabogey.ramp import PERCENT, Ramp, ramp_for
from retrospeedlab.games.scarabogey.reach import sinkable
from retrospeedlab.games.scarabogey.tuning import COLUMNS, VIEW_ROWS

GRID_COLUMNS, GRID_ROWS = 4, 3
CELL_WIDTH, CELL_HEIGHT = 6, 7
ROOM_WIDTH, ROOM_HEIGHT = 5, 6
LEFT, TOP = 4, 4
WALK_TRIES = 24
LAYOUT_TRIES = 6
THEMES = 6
PAR_CAP = 6
CACHED_HOLES = 64
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))
SLOPE_SYMBOLS = {(1, 0): ">", (-1, 0): "<", (0, 1): "v", (0, -1): "^"}
ADJECTIVES = ("MOSSY", "CLOVER", "THISTLE", "BRAMBLE", "DEWY", "PEBBLE", "FERN", "TULIP", "ACORN", "SORREL")
NOUNS = ("NOOK", "BEND", "HOLLOW", "CORNER", "PATCH", "LANE", "DELL", "BANK", "RUN", "GLADE")

Cell = tuple[int, int]
Grid = list[list[str]]


def walk(dice: Dice, length: int) -> list[Cell]:
    best: list[Cell] = []
    for _ in range(WALK_TRIES):
        path = [(dice.roll(GRID_COLUMNS), dice.roll(GRID_ROWS))]
        while len(path) < length:
            column, row = path[-1]
            options = [
                (column + dx, row + dy)
                for dx, dy in STEPS
                if 0 <= column + dx < GRID_COLUMNS and 0 <= row + dy < GRID_ROWS and (column + dx, row + dy) not in path
            ]
            if not options:
                break
            path.append(dice.pick(options))
        best = path if len(path) > len(best) else best
        if len(best) == length:
            break
    return best


def corner(cell: Cell) -> tuple[int, int]:
    return LEFT + cell[0] * CELL_WIDTH, TOP + cell[1] * CELL_HEIGHT


def blank() -> Grid:
    grid = [["#"] * COLUMNS for _ in range(VIEW_ROWS)]
    for row in range(TOP - 1, TOP + GRID_ROWS * CELL_HEIGHT):
        for column in range(LEFT - 1, LEFT + GRID_COLUMNS * CELL_WIDTH):
            grid[row][column] = "%"
    return grid


def room_tiles(cell: Cell) -> list[tuple[int, int]]:
    x, y = corner(cell)
    return [(x + dx, y + dy) for dy in range(ROOM_HEIGHT) for dx in range(ROOM_WIDTH)]


def gate_tiles(first: Cell, second: Cell) -> list[tuple[int, int]]:
    low, high = min(first, second), max(first, second)
    x, y = corner(low)
    if high[0] > low[0]:
        return [(x + ROOM_WIDTH, y + dy) for dy in range(ROOM_HEIGHT)]
    return [(x + dx, y + ROOM_HEIGHT) for dx in range(ROOM_WIDTH)]


def chance(dice: Dice, percent: int) -> bool:
    return dice.roll(PERCENT) < percent


def carve_gate(grid: Grid, dice: Dice, ramp: Ramp, tiles: list[tuple[int, int]], index: int) -> int:
    symbol = "."
    if index and chance(dice, ramp.gate_hazard):
        symbol = "~" if ramp.water and chance(dice, PERCENT // 2) else "="
    narrow = chance(dice, ramp.narrow)
    for position, (column, row) in enumerate(tiles):
        edge = position in (0, len(tiles) - 1)
        grid[row][column] = "%" if narrow and edge else symbol
    return int(symbol != ".")


def patch(grid: Grid, dice: Dice, cell: Cell, symbol: str, size: int, keep: set[tuple[int, int]]) -> None:
    x, y = corner(cell)
    left, top = x + dice.roll(ROOM_WIDTH - size + 1), y + dice.roll(ROOM_HEIGHT - size + 1)
    spots = [(left + dx, top + dy) for dy in range(size) for dx in range(size)]
    if keep.isdisjoint(spots):
        for column, row in spots:
            grid[row][column] = symbol


def slope_room(grid: Grid, dice: Dice, ramp: Ramp, path: list[Cell], index: int, sloped: set[int]) -> None:
    if index in (0, len(path) - 1) or not chance(dice, ramp.slope):
        return
    toward = path[index + 1]
    if index - 1 not in sloped and chance(dice, ramp.uphill):
        toward = path[index - 1]
    direction = (toward[0] - path[index][0], toward[1] - path[index][1])
    for column, row in room_tiles(path[index]):
        grid[row][column] = SLOPE_SYMBOLS[direction]
    sloped.add(index)


def furnish(grid: Grid, dice: Dice, ramp: Ramp, path: list[Cell], keep: set[tuple[int, int]]) -> None:
    sloped: set[int] = set()
    for index, cell in enumerate(path):
        slope_room(grid, dice, ramp, path, index, sloped)
        if index in sloped:
            continue
        if chance(dice, ramp.sand):
            patch(grid, dice, cell, ":", 2, keep)
        if chance(dice, ramp.pond):
            patch(grid, dice, cell, "~", 2, keep)
        if chance(dice, ramp.pins):
            patch(grid, dice, cell, "#", 1, keep)


def layout(dice: Dice, ramp: Ramp, plain: bool) -> tuple[Grid, int, int]:
    path = walk(dice, ramp.rooms)
    grid = blank()
    for cell in path:
        for column, row in room_tiles(cell):
            grid[row][column] = "."
    tee = dice.pick(room_tiles(path[0]))
    cup = dice.pick([tile for tile in room_tiles(path[-1]) if tile != tee])
    hazards = 0
    if not plain:
        hazards = sum(
            carve_gate(grid, dice, ramp, gate_tiles(a, b), index) for index, (a, b) in enumerate(zip(path, path[1:]))
        )
        furnish(grid, dice, ramp, path, {tee, cup})
    else:
        for a, b in zip(path, path[1:]):
            for column, row in gate_tiles(a, b):
                grid[row][column] = "."
    grid[tee[1]][tee[0]], grid[cup[1]][cup[0]] = "T", "O"
    return grid, len(path), hazards


def par_for(rooms: int, hazards: int) -> int:
    return min(PAR_CAP, 1 + (rooms + 1) // 2 + hazards // 2)


@lru_cache(maxsize=CACHED_HOLES)
def endless_hole(seed: int, number: int) -> Hole:
    dice, ramp = dice_for(seed, number), ramp_for(number)
    name = f"{dice.pick(ADJECTIVES)} {dice.pick(NOUNS)}"
    theme = dice.roll(THEMES)
    for attempt in range(LAYOUT_TRIES + 1):
        grid, rooms, hazards = layout(dice, ramp, attempt == LAYOUT_TRIES)
        hole = parse_hole(name, par_for(rooms, hazards), theme, tuple("".join(row) for row in grid))
        if sinkable(hole):
            return hole
    raise RuntimeError(f"Endless hole {number} of seed {seed} has no way to the cup")
