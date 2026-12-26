import pyxel

from retrospeedlab.games.sluicewell.draw import big_text, block, masonry, wet_block
from retrospeedlab.games.sluicewell.palette import (
    DEEP,
    FOAM,
    INK,
    RIVER,
    SPRAY,
    STEEL,
)
from retrospeedlab.games.sluicewell.screens import draw_keeper
from retrospeedlab.games.sluicewell.tuning import CELL

WELL_X, WELL_Y, WELL_COLUMNS, WELL_ROWS, GAP = 74, 60, 8, 10, 5
FILLED, ROD, DEBRIS_ROW, DEBRIS = (6, 7, 8), 1, 9, (2, 1, 7, 7, 0, 4, 7, 3)
SPLASH, SPLASH_DEPTH, LANDS, FLASH_FROM, CLEARED, DRAINED = 44, 44, 96, 100, 124, 164
LOW_WATER, HIGH_WATER = 2 * CELL, 5 * CELL


def rod_top(clock: int) -> int:
    if clock < SPLASH:
        return max(-3 * CELL, -3 * CELL + 4 * (clock - 24))
    return min(
        FILLED[0] * CELL, SPLASH_DEPTH + (clock - SPLASH) * (FILLED[0] * CELL - SPLASH_DEPTH) // (LANDS - SPLASH)
    )


def sluice(clock: int) -> None:
    masonry()
    width, height = WELL_COLUMNS * CELL, WELL_ROWS * CELL
    pyxel.rect(WELL_X - 4, WELL_Y - 4, width + 8, height + 8, STEEL)
    pyxel.rect(WELL_X, WELL_Y, width, height, INK)
    level = LOW_WATER + (HIGH_WATER - LOW_WATER) * min(clock, LANDS) // LANDS
    if clock >= CLEARED:
        level = level * max(0, DRAINED - clock) // (DRAINED - CLEARED)
    surface = WELL_Y + height - level
    pyxel.rect(WELL_X, surface, width, level, DEEP)
    flashing = FLASH_FROM <= clock < CLEARED
    if clock < CLEARED:
        for row in FILLED:
            for column in range(WELL_COLUMNS):
                x, y = WELL_X + column * CELL, WELL_Y + row * CELL
                if column != GAP:
                    (wet_block if y >= surface else block)(column % 6 + 1, x, y)
                if flashing and clock // 3 % 2:
                    pyxel.rect(x, y, CELL, CELL, FOAM)
        pyxel.clip(WELL_X, WELL_Y, width, height)
        for part in range(3):
            block(ROD, WELL_X + GAP * CELL, WELL_Y + rod_top(clock) + part * CELL)
        pyxel.clip()
        if SPLASH <= clock < SPLASH + 16:
            for drop in range(6):
                rise = (clock - SPLASH) * (6 - drop % 3)
                pyxel.pset(WELL_X + GAP * CELL + drop * 3 - 2, surface - rise + (clock - SPLASH) ** 2 // 4, SPRAY)
    for column, cell in enumerate(DEBRIS):
        if cell:
            (wet_block if level else block)(cell, WELL_X + column * CELL, WELL_Y + DEBRIS_ROW * CELL)
    pyxel.line(WELL_X, surface, WELL_X + width - 1, surface, SPRAY)
    if CLEARED <= clock < DRAINED + 30:
        for stream in range(5):
            y = WELL_Y + height - 4 + stream % 3
            pyxel.line(WELL_X + width + 4, y, WELL_X + width + 14 + (clock + stream * 5) % 12, y + 2, RIVER)
        big_text(WELL_X + width // 2, WELL_Y + 20 - min(12, (clock - CLEARED) // 3), "SLUICE!", (SPRAY, INK), 2)
    draw_keeper(WELL_X + width + 30, WELL_Y + height + 4, clock)
