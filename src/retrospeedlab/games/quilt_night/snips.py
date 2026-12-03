from retrospeedlab.games.quilt_night.cloth import OPPOSITE, SEAM, STEPS, Point, edge, on_seam
from retrospeedlab.games.quilt_night.codes import DOWN, IDLE, LEFT, LEFT_HAND, PACING, RESTING, RIGHT, UP
from retrospeedlab.games.quilt_night.layout import (
    NEEDLE_X,
    NEEDLE_Y,
    SNIP_HAND,
    SNIP_HEADING,
    SNIP_SIZE,
    SNIP_SLOTS,
    SNIP_STATE,
    SNIP_WAIT,
    SNIP_X,
    SNIP_Y,
    SNIPS,
)
from retrospeedlab.games.quilt_night.quilt import Snip
from retrospeedlab.games.quilt_night.tuning import CELL, COLUMNS, ROWS, SNIP_REACH, SNIP_RESPAWN_FRAMES
from retrospeedlab.games.shared.ram import Memory

LEFT_OF = {UP: LEFT, LEFT: DOWN, DOWN: RIGHT, RIGHT: UP}
RIGHT_OF = {UP: RIGHT, RIGHT: DOWN, DOWN: LEFT, LEFT: UP}
SCAN_STEP = 2


def snip_base(slot: int) -> int:
    return SNIPS + slot * SNIP_SIZE


def pacing_snips(ram: Memory) -> list[int]:
    return [snip_base(slot) for slot in range(SNIP_SLOTS) if ram[snip_base(slot) + SNIP_STATE] == PACING]


def place_snip(ram: bytearray, slot: int, snip: Snip) -> None:
    base = snip_base(slot)
    ram[base + SNIP_STATE], ram[base + SNIP_HAND], ram[base + SNIP_HEADING] = PACING, snip.hand, snip.heading
    ram[base + SNIP_X], ram[base + SNIP_Y], ram[base + SNIP_WAIT] = snip.column * CELL, snip.row * CELL, 0


def clear_snips(ram: bytearray) -> None:
    ram[SNIPS : SNIPS + SNIP_SLOTS * SNIP_SIZE] = bytes(SNIP_SLOTS * SNIP_SIZE)


def chosen(ram: Memory, point: Point, heading: int, hand: int) -> int | None:
    turns = LEFT_OF if hand == LEFT_HAND else RIGHT_OF
    other = RIGHT_OF if hand == LEFT_HAND else LEFT_OF
    for direction in (turns[heading], heading, other[heading], OPPOSITE[heading]):
        if edge(ram, point, direction) == SEAM:
            return direction
    return None


def rest(ram: bytearray, base: int) -> None:
    ram[base + SNIP_STATE], ram[base + SNIP_WAIT] = RESTING, SNIP_RESPAWN_FRAMES


def far_seam(ram: Memory) -> Point:
    needle = ram[NEEDLE_X] // CELL, ram[NEEDLE_Y] // CELL
    best, distance = needle, -1
    for row in range(0, ROWS + 1, SCAN_STEP):
        for column in range(0, COLUMNS + 1, SCAN_STEP):
            far = abs(column - needle[0]) + abs(row - needle[1])
            if far > distance and on_seam(ram, (column, row)):
                best, distance = (column, row), far
    return best


def wake(ram: bytearray, base: int) -> None:
    ram[base + SNIP_WAIT] = max(0, ram[base + SNIP_WAIT] - 1)
    if ram[base + SNIP_WAIT]:
        return
    column, row = far_seam(ram)
    place_snip(ram, (base - SNIPS) // SNIP_SIZE, Snip(column, row, ram[base + SNIP_HAND], ram[base + SNIP_HEADING]))


def pace(ram: bytearray, base: int, speed: int) -> None:
    for _ in range(speed):
        x, y = ram[base + SNIP_X], ram[base + SNIP_Y]
        if x % CELL == 0 and y % CELL == 0:
            heading = chosen(ram, (x // CELL, y // CELL), ram[base + SNIP_HEADING], ram[base + SNIP_HAND])
            if heading is None:
                rest(ram, base)
                return
            ram[base + SNIP_HEADING] = heading
        dx, dy = STEPS[ram[base + SNIP_HEADING]]
        ram[base + SNIP_X], ram[base + SNIP_Y] = x + dx, y + dy


def move_snips(ram: bytearray, speed: int) -> None:
    for slot in range(SNIP_SLOTS):
        base = snip_base(slot)
        state = ram[base + SNIP_STATE]
        if state == PACING:
            pace(ram, base, speed)
        elif state == RESTING:
            wake(ram, base)
        elif state != IDLE:
            raise ValueError(f"Snip {slot} is in the unknown state {state}")


def snipped(ram: Memory) -> bool:
    x, y = ram[NEEDLE_X], ram[NEEDLE_Y]
    return any(abs(ram[base + SNIP_X] - x) + abs(ram[base + SNIP_Y] - y) <= SNIP_REACH for base in pacing_snips(ram))
