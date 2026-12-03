from retrospeedlab.games.fusehop.chambers import Chamber
from retrospeedlab.games.fusehop.codes import (
    CRATE,
    CRAWLER,
    DARTER,
    FLOOR,
    LIFT,
    LOCKED_LIFT,
    MORE_JARS,
    PIN,
    PIT,
    QUICK_FUSE,
    ROCK,
    SPIKES,
    START,
    STEPS,
)
from retrospeedlab.games.fusehop.layout import CHAMBER_CLOCK, GRID
from retrospeedlab.games.fusehop.tuning import (
    COLUMNS,
    FIELD_LEFT,
    FIELD_TOP,
    HALF_TILE,
    ROWS,
    SPIKE_PERIOD,
    TILE,
    TILES,
)
from retrospeedlab.games.shared.ram import Memory, word

MARKS = {
    "#": ROCK,
    "%": CRATE,
    ".": FLOOR,
    "o": PIT,
    "^": SPIKES,
    "S": START,
    "P": PIN,
    "L": LIFT,
    "j": MORE_JARS,
    "f": QUICK_FUSE,
    "c": FLOOR,
    "d": FLOOR,
}
FOE_MARKS = {"c": CRAWLER, "d": DARTER}


def chamber_kinds(chamber: Chamber) -> bytes:
    if len(chamber.rows) != ROWS or any(len(row) != COLUMNS for row in chamber.rows):
        raise ValueError(f"A chamber is {ROWS} rows of {COLUMNS} marks: {chamber.rows}")
    kinds = bytes(MARKS[mark] for row in chamber.rows for mark in row)
    if PIN in kinds:
        kinds = kinds.replace(bytes((LIFT,)), bytes((LOCKED_LIFT,)))
    lifts = 0 if chamber.borer_path else 1
    if kinds.count(START) != 1 or kinds.count(LIFT) + kinds.count(LOCKED_LIFT) != lifts:
        raise ValueError(f"A chamber has one start and {lifts} lift: {chamber.rows}")
    if any(kinds[tile] != ROCK for tile in range(TILES) if border(tile)):
        raise ValueError(f"A chamber is walled in by rock: {chamber.rows}")
    return kinds


def foe_spawns(chamber: Chamber) -> list[tuple[int, int]]:
    marks = "".join(chamber.rows)
    return [(FOE_MARKS[mark], tile) for tile, mark in enumerate(marks) if mark in FOE_MARKS]


def load_chamber(ram: bytearray, chamber: Chamber) -> None:
    ram[GRID : GRID + TILES] = chamber_kinds(chamber)


def kind(ram: Memory, tile: int) -> int:
    return ram[GRID + tile]


def set_kind(ram: bytearray, tile: int, value: int) -> None:
    ram[GRID + tile] = value


def find(ram: Memory, wanted: int) -> int:
    return ram[GRID : GRID + TILES].find(bytes((wanted,)))


def border(tile: int) -> bool:
    row, column = divmod(tile, COLUMNS)
    return row in (0, ROWS - 1) or column in (0, COLUMNS - 1)


def neighbor(tile: int, direction: int) -> int | None:
    row, column = divmod(tile, COLUMNS)
    step_x, step_y = STEPS[direction]
    row, column = row + step_y, column + step_x
    return row * COLUMNS + column if 0 <= row < ROWS and 0 <= column < COLUMNS else None


def tile_center(tile: int) -> tuple[int, int]:
    row, column = divmod(tile, COLUMNS)
    return column * TILE + HALF_TILE, row * TILE + HALF_TILE


def tile_of(x: int, y: int) -> int:
    return min(max(y, 0) // TILE, ROWS - 1) * COLUMNS + min(max(x, 0) // TILE, COLUMNS - 1)


def screen_point(point: tuple[int, int]) -> tuple[int, int]:
    return FIELD_LEFT + point[0], FIELD_TOP + point[1]


def pins_left(ram: Memory) -> int:
    return ram[GRID : GRID + TILES].count(bytes((PIN,)))


def spike_phase(ram: Memory) -> tuple[bool, int]:
    clock = word(ram, CHAMBER_CLOCK)
    return bool(clock // SPIKE_PERIOD % 2), SPIKE_PERIOD - clock % SPIKE_PERIOD


def spikes_up(ram: Memory) -> bool:
    return spike_phase(ram)[0]
