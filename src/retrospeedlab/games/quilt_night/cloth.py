from retrospeedlab.games.quilt_night.codes import DOWN, LEFT, RIGHT, UP
from retrospeedlab.games.quilt_night.layout import CLOTH, CLOTH_BYTES
from retrospeedlab.games.quilt_night.tuning import CELL, COLUMNS, ROWS
from retrospeedlab.games.shared.ram import Memory

Point = tuple[int, int]
Cell = tuple[int, int]

DEAD, SEAM, OPEN = range(3)
STEPS = {UP: (0, -1), DOWN: (0, 1), LEFT: (-1, 0), RIGHT: (1, 0)}
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}
ROW_MASK = (1 << COLUMNS) - 1


def cloth_bits(ram: Memory) -> int:
    return int.from_bytes(ram[CLOTH : CLOTH + CLOTH_BYTES], "little")


def store_bits(ram: bytearray, bits: int) -> None:
    ram[CLOTH : CLOTH + CLOTH_BYTES] = bits.to_bytes(CLOTH_BYTES, "little")


def row_masks(bits: int) -> list[int]:
    return [bits >> row * COLUMNS & ROW_MASK for row in range(ROWS)]


def sewn_count(ram: Memory) -> int:
    return cloth_bits(ram).bit_count()


def marked(ram: Memory, base: int, column: int, row: int) -> bool:
    index = row * COLUMNS + column
    return bool(ram[base + index // 8] >> index % 8 & 1)


def sewn(ram: Memory, column: int, row: int) -> bool:
    if not (0 <= column < COLUMNS and 0 <= row < ROWS):
        return True
    return marked(ram, CLOTH, column, row)


def sewn_at(ram: Memory, x: int, y: int) -> bool:
    return sewn(ram, x // CELL, y // CELL)


def flanks(point: Point, direction: int) -> tuple[Cell, Cell]:
    column, row = point
    if direction == UP:
        return (column - 1, row - 1), (column, row - 1)
    if direction == DOWN:
        return (column - 1, row), (column, row)
    if direction == LEFT:
        return (column - 1, row - 1), (column - 1, row)
    return (column, row - 1), (column, row)


def edge(ram: Memory, point: Point, direction: int) -> int:
    first, second = flanks(point, direction)
    return int(not sewn(ram, *first)) + int(not sewn(ram, *second))


def around(point: Point) -> tuple[Cell, ...]:
    column, row = point
    return (column - 1, row - 1), (column, row - 1), (column - 1, row), (column, row)


def on_seam(ram: Memory, point: Point) -> bool:
    cells = [sewn(ram, *cell) for cell in around(point)]
    return any(cells) and not all(cells)


def interior(ram: Memory, point: Point) -> bool:
    return not any(sewn(ram, *cell) for cell in around(point))


def stepped(point: Point, direction: int) -> Point:
    dx, dy = STEPS[direction]
    return point[0] + dx, point[1] + dy


def heading_to(start: Point, end: Point) -> int:
    if end[0] != start[0]:
        return RIGHT if end[0] > start[0] else LEFT
    return DOWN if end[1] > start[1] else UP
