from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.sluicewell.codes import EMPTY, RUBBLE
from retrospeedlab.games.sluicewell.layout import WELL
from retrospeedlab.games.sluicewell.stones import Cell
from retrospeedlab.games.sluicewell.tuning import COLUMNS, ROWS, WELL_CELLS

RUBBLE_MARK = "#"


def row_start(y: int) -> int:
    return WELL + y * COLUMNS


def blocked(ram: Memory, x: int, y: int) -> bool:
    if x < 0 or x >= COLUMNS or y >= ROWS:
        return True
    return y >= 0 and ram[row_start(y) + x] != EMPTY


def row_full(ram: Memory, y: int) -> bool:
    return EMPTY not in ram[row_start(y) : row_start(y) + COLUMNS]


def full_rows(ram: Memory) -> list[int]:
    return [y for y in range(ROWS) if row_full(ram, y)]


def collapse(ram: bytearray, cleared: list[int]) -> None:
    kept = [bytes(ram[row_start(y) : row_start(y) + COLUMNS]) for y in range(ROWS) if y not in cleared]
    ram[WELL : WELL + WELL_CELLS] = bytes(COLUMNS * len(cleared)) + b"".join(kept)


def push_up(ram: bytearray, gap: int) -> bool:
    overflow = any(ram[row_start(0) : row_start(0) + COLUMNS])
    rubble = bytes(EMPTY if x == gap else RUBBLE for x in range(COLUMNS))
    ram[WELL : WELL + WELL_CELLS] = bytes(ram[row_start(1) : WELL + WELL_CELLS]) + rubble
    return overflow


def lay_debris(ram: bytearray, debris: tuple[str, ...]) -> None:
    ram[WELL : WELL + WELL_CELLS] = bytes(WELL_CELLS)
    top = ROWS - len(debris)
    for offset, pattern in enumerate(debris):
        for x, mark in enumerate(pattern):
            ram[row_start(top + offset) + x] = RUBBLE if mark == RUBBLE_MARK else EMPTY


def well_cells(ram: Memory) -> bytes:
    return bytes(ram[WELL : WELL + WELL_CELLS])


def settled(ram: Memory, cells: list[Cell]) -> list[Cell]:
    placed: list[Cell] = []
    for x, y in sorted(cells, key=lambda cell: -cell[1]):
        while not blocked(ram, x, y + 1) and (x, y + 1) not in placed:
            y += 1
        placed.append((x, y))
    return placed
