from retrospeedlab.games.shared.ram import set_triple, set_word, word
from retrospeedlab.games.sluicewell.bag import surge_gap
from retrospeedlab.games.sluicewell.codes import (
    BUBBLE,
    DOUBLE,
    DOUBLE_BANNER,
    DUST,
    IDLE,
    LAND,
    ROW,
    SLUICE,
    SLUICE_BANNER,
    SPARK,
    SURGE,
    SURGE_BANNER,
)
from retrospeedlab.games.sluicewell.effects import banner, burst, shake, signal
from retrospeedlab.games.sluicewell.fall import wet
from retrospeedlab.games.sluicewell.layout import (
    ACTIVE,
    FLASH_ROWS,
    FLASH_TIMER,
    ROWS_CLEARED,
    SLUICES,
    STONE,
    STONES_PLACED,
    SURGE_TIMER,
    TOTAL_ROWS,
    TOTAL_STONES,
    WELL,
)
from retrospeedlab.games.sluicewell.piece import active_cells
from retrospeedlab.games.sluicewell.stage import current_lock
from retrospeedlab.games.sluicewell.stones import Cell
from retrospeedlab.games.sluicewell.tuning import (
    BYTE_LIMIT,
    CELL,
    COLUMNS,
    COUNT_LIMIT,
    FLASH_FRAMES,
    SHAKE_FRAMES,
    WELL_LEFT,
    WELL_TOP,
    WELL_WIDTH,
)
from retrospeedlab.games.sluicewell.water import drain, raise_water
from retrospeedlab.games.sluicewell.well import collapse, full_rows, push_up, settled

HALF_CELL = CELL // 2
SPARKS_PER_ROW = 6
SPARK_SPEED = 3
DUST_PUFFS = 3
DOUBLE_ROWS = 2
BUBBLES = 2


def count_up(ram: bytearray, address: int, amount: int) -> None:
    set_word(ram, address, min(COUNT_LIMIT, word(ram, address) + amount))


def crumble(ram: bytearray, cells: list[Cell]) -> list[Cell]:
    landed = settled(ram, cells)
    for x, y in set(landed) - set(cells):
        burst(ram, (WELL_LEFT + x * CELL + HALF_CELL, WELL_TOP + y * CELL + HALF_CELL), BUBBLE, BUBBLES, 1)
    return landed


def embed(ram: bytearray) -> bool:
    cells = crumble(ram, active_cells(ram)) if wet(ram) else active_cells(ram)
    if any(y < 0 for _, y in cells):
        return False
    for x, y in cells:
        ram[WELL + y * COLUMNS + x] = ram[STONE] + 1
    x, y = max(cells, key=lambda cell: cell[1])
    burst(ram, (WELL_LEFT + x * CELL + HALF_CELL, WELL_TOP + (y + 1) * CELL), DUST, DUST_PUFFS, 1)
    signal(ram, LAND)
    count_up(ram, STONES_PLACED, 1)
    count_up(ram, TOTAL_STONES, 1)
    return True


def celebrate(ram: bytearray, rows: list[int]) -> None:
    set_triple(ram, FLASH_ROWS, sum(1 << y for y in rows))
    ram[FLASH_TIMER] = FLASH_FRAMES
    for y in rows:
        for x in range(0, WELL_WIDTH, WELL_WIDTH // 3):
            burst(ram, (WELL_LEFT + x + HALF_CELL, WELL_TOP + y * CELL), SPARK, SPARKS_PER_ROW // 3, SPARK_SPEED)
    signal(ram, ROW)
    if len(rows) == DOUBLE_ROWS:
        banner(ram, DOUBLE_BANNER)
        signal(ram, DOUBLE)


def clear_rows(ram: bytearray) -> None:
    rows = full_rows(ram)
    if not rows:
        return
    collapse(ram, rows)
    ram[ROWS_CLEARED] = min(BYTE_LIMIT, ram[ROWS_CLEARED] + len(rows))
    count_up(ram, TOTAL_ROWS, len(rows))
    celebrate(ram, rows)
    if drain(ram, len(rows)):
        count_up(ram, SLUICES, 1)
        banner(ram, SLUICE_BANNER)
        shake(ram, SHAKE_FRAMES)
        signal(ram, SLUICE)


def surge_due(ram: bytearray) -> bool:
    every = current_lock(ram).surge
    if not every:
        return False
    ram[SURGE_TIMER] = max(0, ram[SURGE_TIMER] - 1)
    if ram[SURGE_TIMER]:
        return False
    ram[SURGE_TIMER] = every
    return True


def surge(ram: bytearray) -> bool:
    overflow = push_up(ram, surge_gap(ram))
    banner(ram, SURGE_BANNER)
    signal(ram, SURGE)
    return not overflow


def settle(ram: bytearray) -> bool:
    ram[ACTIVE] = IDLE
    if not embed(ram):
        return False
    raise_water(ram, current_lock(ram).rise)
    clear_rows(ram)
    return True
