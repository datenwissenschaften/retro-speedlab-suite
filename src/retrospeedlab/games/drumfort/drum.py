from retrospeedlab.games.drumfort.codes import TURNED
from retrospeedlab.games.drumfort.effects import signal
from retrospeedlab.games.drumfort.grid import COLUMNS, LANE_HEIGHT, LANES
from retrospeedlab.games.drumfort.layout import (
    CRANK,
    GARRISON,
    GARRISON_SIZE,
    SPIN_TIMER,
    TURN,
    TURN_TIMER,
    TURN_UP,
    TURNS,
)
from retrospeedlab.games.drumfort.tuning import SPIN_FRAMES, TURN_FRAMES
from retrospeedlab.games.shared.ram import Memory, set_word, word

WORD_TOP = 0xFFFF


def row_facing(ram: Memory, lane: int) -> int:
    return (lane - ram[TURN]) % LANES


def lane_of_row(ram: Memory, row: int) -> int:
    return (row + ram[TURN]) % LANES


def slot(row: int, column: int) -> int:
    return GARRISON + (row * COLUMNS + column) * GARRISON_SIZE


def post(ram: Memory, lane: int, column: int) -> int:
    return slot(row_facing(ram, lane), column)


def turning(ram: Memory) -> bool:
    return ram[TURN_TIMER] > 0


def spinning(ram: Memory) -> bool:
    return ram[SPIN_TIMER] > 0


def turn_drum(ram: bytearray, up: bool) -> None:
    ram[TURN] = (ram[TURN] + (LANES - 1 if up else 1)) % LANES
    ram[TURN_TIMER], ram[TURN_UP], ram[SPIN_TIMER] = TURN_FRAMES, int(up), TURN_FRAMES + SPIN_FRAMES
    set_word(ram, TURNS, min(WORD_TOP, word(ram, TURNS) + 1))
    signal(ram, TURNED)


def tick_drum(ram: bytearray) -> None:
    if ram[TURN_TIMER]:
        ram[CRANK] = (ram[CRANK] + 1) & 0xFF
    ram[TURN_TIMER] = max(0, ram[TURN_TIMER] - 1)
    ram[SPIN_TIMER] = max(0, ram[SPIN_TIMER] - 1)


def turn_offset(ram: Memory) -> int:
    travel = ram[TURN_TIMER] * LANE_HEIGHT // TURN_FRAMES
    return travel if ram[TURN_UP] else -travel
