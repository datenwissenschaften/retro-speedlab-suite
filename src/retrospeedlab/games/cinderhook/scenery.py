from dataclasses import dataclass
from functools import lru_cache

import pyxel

from retrospeedlab.games.cinderhook.codes import CLEAR, NAILS, SOLID
from retrospeedlab.games.cinderhook.draw import glow, recolor, sprite, tile
from retrospeedlab.games.cinderhook.endless_levels import CACHED_LEVELS, endless_course
from retrospeedlab.games.cinderhook.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, MODE, STAGE
from retrospeedlab.games.cinderhook.palette import BARK, BONE, GOLD, NIGHT, ORANGE, RED, WOOD
from retrospeedlab.games.cinderhook.stages import STAGES, in_boss_stage
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.themes import Theme
from retrospeedlab.games.cinderhook.tuning import PLAYFIELD_TOP, ROWS, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.ram import word

WINDOW_EVERY = 7
VISIBLE_COLUMNS = SCREEN_WIDTH // TILE + 1
POLE_HEIGHT = 72
LANTERN_RADIUS = 9


@dataclass(slots=True, frozen=True)
class Cell:
    row: int
    name: str
    open_left: bool
    open_right: bool


def code_at(course: Course, column: int, row: int) -> int:
    if column < 0 or column >= course.columns or row < 0 or row >= ROWS:
        return 0
    return course.tiles[column * ROWS + row]


def cell_look(course: Course, column: int, row: int) -> str:
    if code_at(course, column, row) == NAILS:
        return "Nails"
    depth = next(depth for depth in range(ROWS) if code_at(course, column, row - depth - 1) != SOLID)
    if depth == 0:
        return "Roof cap"
    if depth >= 2 and (column * 7 + row // 2 * 13 + column * column * 3) % WINDOW_EVERY == 0:
        return "Window"
    return "Wall A" if (column + row) % 2 else "Wall B"


def column_cells(course: Course, column: int) -> tuple[Cell, ...]:
    return tuple(
        Cell(
            row,
            cell_look(course, column, row),
            code_at(course, column - 1, row) != SOLID,
            code_at(course, column + 1, row) != SOLID,
        )
        for row in range(ROWS)
        if code_at(course, column, row) in (SOLID, NAILS)
    )


Cells = tuple[tuple[Cell, ...], ...]


def course_cells(course: Course) -> Cells:
    return tuple(column_cells(course, column) for column in range(course.columns))


CELLS = tuple(course_cells(course) for course in STAGES)


@lru_cache(maxsize=CACHED_LEVELS)
def endless_cells(seed: int, number: int) -> Cells:
    return course_cells(endless_course(seed, number))


def level_cells(ram: bytes) -> Cells:
    if ram[ENDLESS]:
        return endless_cells(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED))
    return CELLS[ram[STAGE]]


def ground_row(course: Course, column: int) -> int:
    return next(row for row in range(ROWS) if code_at(course, column, row) == SOLID)


def draw_cell(cell: Cell, x: int) -> None:
    y = PLAYFIELD_TOP + cell.row * TILE
    if cell.name == "Nails":
        sprite(cell.name, x, y, False)
        return
    tile(cell.name, x, y)
    if cell.open_left:
        pyxel.line(x, y, x, y + TILE - 1, NIGHT)
    if cell.open_right:
        pyxel.line(x + TILE - 1, y, x + TILE - 1, y + TILE - 1, NIGHT)


def draw_tiles(columns: Cells, theme: Theme, camera: int) -> None:
    first = camera // TILE
    recolor(theme.roof)
    for column in range(first, min(len(columns), first + VISIBLE_COLUMNS + 1)):
        for cell in columns[column]:
            draw_cell(cell, column * TILE - camera)
    pyxel.pal()


def draw_goal(ram: bytes, course: Course, camera: int, frame: int) -> None:
    if in_boss_stage(ram):
        return
    column = course.goal_x // TILE + 2
    x = column * TILE + TILE // 2 - camera
    base = PLAYFIELD_TOP + ground_row(course, column) * TILE
    top = base - POLE_HEIGHT
    pyxel.rect(x - 1, top, 3, POLE_HEIGHT, BARK)
    pyxel.line(x - 1, top, x - 1, base, WOOD)
    pyxel.line(x - 12, top + 6, x + 12, top + 6, BARK)
    lit = ram[MODE] == CLEAR
    if lit:
        glow(x, top + 18, LANTERN_RADIUS + 10 + frame % 4, GOLD, 0.35)
    pyxel.elli(x - LANTERN_RADIUS, top + 10, LANTERN_RADIUS * 2, 16, RED if lit else BARK)
    pyxel.rect(x - 4, top + 8, 9, 3, GOLD)
    pyxel.rect(x - 4, top + 25, 9, 3, GOLD)
    pyxel.elli(x - 3, top + 13, 6, 10, BONE if lit else ORANGE)
    pyxel.tri(x - 4, top - 2, x + 4, top - 2, x, top - 8 - frame // 8 % 2, ORANGE if lit else BARK)
