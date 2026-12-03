import pyxel

from retrospeedlab.games.shared.ram import Memory, triple
from retrospeedlab.games.sluicewell import layout as at
from retrospeedlab.games.sluicewell.codes import CLEAR, EMPTY, FALLING, FINALE, IDLE, PLAY
from retrospeedlab.games.sluicewell.draw import block, cell_x, cell_y, wet_block
from retrospeedlab.games.sluicewell.palette import DEEP, FOAM, INK, MIST, NIGHT, RIVER, SPRAY, STEEL
from retrospeedlab.games.sluicewell.piece import active_cells, landing_row, stone_x
from retrospeedlab.games.sluicewell.stones import stone_cells
from retrospeedlab.games.sluicewell.tuning import (
    CELL,
    CLEAR_FRAMES,
    COLUMNS,
    FINALE_FRAMES,
    FLASH_FRAMES,
    MAX_WATER,
    ROWS,
    WELL_BOTTOM,
    WELL_HEIGHT,
    WELL_LEFT,
    WELL_TOP,
    WELL_WIDTH,
)
from retrospeedlab.games.sluicewell.water import surface_y

COPING = 4
WAVE = (0, 1, 1, 0, -1, -1)
WAVE_STEP = 4
SHIMMER_GAP, SHIMMER_SKEW, SHIMMER_SLOW, SHIMMER_LENGTH = 9, 37, 3, 18
FLASH_COLORS = (RIVER, SPRAY, FOAM)
GLINT_EVERY = 23


def water_level(ram: Memory) -> int:
    notches = ram[at.WATER]
    if ram[at.MODE] == CLEAR:
        return notches + (MAX_WATER - notches) * (CLEAR_FRAMES - ram[at.MODE_TIMER]) // CLEAR_FRAMES
    if ram[at.MODE] == FINALE:
        return notches + (MAX_WATER - notches) * (FINALE_FRAMES - ram[at.MODE_TIMER]) // FINALE_FRAMES
    return notches


def draw_frame() -> None:
    left, top = WELL_LEFT - COPING, WELL_TOP - COPING
    pyxel.rect(left, top, WELL_WIDTH + 2 * COPING, WELL_HEIGHT + 2 * COPING, STEEL)
    pyxel.rectb(left, top, WELL_WIDTH + 2 * COPING, WELL_HEIGHT + 2 * COPING, INK)
    pyxel.line(left + 1, top + 1, left + WELL_WIDTH + 2 * COPING - 2, top + 1, MIST)
    pyxel.rect(WELL_LEFT, WELL_TOP, WELL_WIDTH, WELL_HEIGHT, INK)
    for column in range(1, COLUMNS):
        pyxel.line(cell_x(column), WELL_TOP, cell_x(column), WELL_BOTTOM - 1, NIGHT)


def draw_water_body(surface: int, frame: int) -> None:
    if surface >= WELL_BOTTOM:
        return
    pyxel.rect(WELL_LEFT, surface, WELL_WIDTH, WELL_BOTTOM - surface, DEEP)
    for y in range(surface + SHIMMER_GAP, WELL_BOTTOM, SHIMMER_GAP):
        start = (y * SHIMMER_SKEW + frame // SHIMMER_SLOW) % WELL_WIDTH
        pyxel.line(WELL_LEFT + start, y, WELL_LEFT + min(WELL_WIDTH - 1, start + SHIMMER_LENGTH), y, RIVER)


def stone_block(cell: int, column: int, row: int, surface: int) -> None:
    paint = wet_block if cell_y(row) + CELL > surface else block
    paint(cell, cell_x(column), cell_y(row))


def draw_settled(ram: Memory, surface: int) -> None:
    for row in range(ROWS):
        for column in range(COLUMNS):
            cell = ram[at.WELL + row * COLUMNS + column]
            if cell != EMPTY:
                stone_block(cell, column, row, surface)


def draw_ghost(ram: Memory) -> None:
    if ram[at.ACTIVE] != FALLING:
        return
    row = landing_row(ram)
    for dx, dy in stone_cells(ram[at.STONE], ram[at.TURN_STATE]):
        if row + dy >= 0:
            pyxel.rectb(cell_x(stone_x(ram) + dx) + 1, cell_y(row + dy) + 1, CELL - 2, CELL - 2, STEEL)


def draw_stone(ram: Memory, surface: int) -> None:
    if ram[at.MODE] != PLAY or ram[at.ACTIVE] == IDLE:
        return
    for column, row in active_cells(ram):
        if row >= 0:
            stone_block(ram[at.STONE] + 1, column, row, surface)


def draw_surface(surface: int, frame: int) -> None:
    if surface >= WELL_BOTTOM:
        return
    for x in range(WELL_WIDTH):
        y = surface + WAVE[(x // WAVE_STEP + frame // WAVE_STEP) % len(WAVE)]
        pyxel.pset(WELL_LEFT + x, max(WELL_TOP, y), SPRAY)
        if (x + frame) % GLINT_EVERY == 0:
            pyxel.pset(WELL_LEFT + x, max(WELL_TOP, y + 2), FOAM)


def draw_flash(ram: Memory) -> None:
    if not ram[at.FLASH_TIMER]:
        return
    rows = triple(ram, at.FLASH_ROWS)
    color = FLASH_COLORS[min(len(FLASH_COLORS) - 1, ram[at.FLASH_TIMER] * len(FLASH_COLORS) // FLASH_FRAMES)]
    for row in range(ROWS):
        if rows >> row & 1:
            pyxel.rect(WELL_LEFT, cell_y(row), WELL_WIDTH, CELL, color)


def draw_well(ram: Memory) -> None:
    surface = surface_y(water_level(ram))
    draw_frame()
    pyxel.clip(WELL_LEFT, WELL_TOP, WELL_WIDTH, WELL_HEIGHT)
    draw_water_body(surface, ram[at.FRAME])
    draw_settled(ram, surface)
    draw_ghost(ram)
    draw_stone(ram, surface)
    draw_surface(surface, ram[at.FRAME])
    draw_flash(ram)
    pyxel.clip()
