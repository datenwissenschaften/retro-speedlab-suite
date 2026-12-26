import pyxel

from retrospeedlab.games.duskstep.cast import PROP, blit
from retrospeedlab.games.duskstep.palette import COBBLE, CREAM, FOX, INK, NIGHT, ROOF, STONE, SUN, WOOD
from retrospeedlab.games.duskstep.sheet import FONT
from retrospeedlab.games.shared.font import write
from retrospeedlab.games.shared.lab import (
    FLOOR_Y,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WINDOW_X,
    WINDOW_Y,
    LabInk,
    draw_bricks,
    draw_lab_room,
)

ROOM = 24
LAB_INK = LabInk(FONT, INK, ROOF, NIGHT, SUN, FOX, CREAM, COBBLE, NIGHT, SUN, WOOD)
SILL = (WINDOW_X + WINDOW_WIDTH // 2, WINDOW_Y + WINDOW_HEIGHT + 5)
DESK_X, DESK_TOP, DESK_WIDTH = 92, 140, 54
BAG_SPOT = (DESK_X + 14, DESK_TOP)
BOX_SPOT = (60, FLOOR_Y)
RACK_X, RACK_Y, CUBBY, RACK_COLUMNS, RACK_ROWS = 20, 34, 18, 6, 4
SORT_DESK_TOP = 150


def desk(left: int, top: int, width: int) -> None:
    pyxel.rect(left, top, width, 5, WOOD)
    pyxel.line(left, top, left + width - 1, top, SUN)
    for leg in (left + 3, left + width - 6):
        pyxel.rect(leg, top + 5, 3, FLOOR_Y - top - 5, WOOD)


def shoebox(x: int, y: int, open_lid: bool) -> None:
    blit("Shoebox", x, y, False, PROP)
    if not open_lid:
        return
    pyxel.rect(x - 8, y - 10, 16, 4, CREAM)
    blit("Shoe", x - 3, y - 6, False, PROP)
    blit("Shoe", x + 4, y - 7, True, PROP)
    pyxel.rect(x - 9, y - 19, 16, 4, ROOF)


def lodge(clock: int, ink: LabInk, bag: bool) -> None:
    draw_lab_room(ROOM, ink, clock)
    desk(DESK_X, DESK_TOP, DESK_WIDTH)
    if bag:
        blit("Post bag", *BAG_SPOT, False, PROP)
    blit("Letter", DESK_X + 38, DESK_TOP, False, PROP)


def cubby(column: int, row: int, filled: bool) -> None:
    x, y = RACK_X + column * (CUBBY + 2), RACK_Y + row * (CUBBY + 8)
    pyxel.rect(x, y, CUBBY, CUBBY, INK)
    if filled:
        pyxel.rect(x + 3, y + 8, CUBBY - 6, CUBBY - 9, CREAM)
        pyxel.pset(x + CUBBY - 6, y + 9, FOX)
    pyxel.rect(x, y + CUBBY, CUBBY, 7, WOOD)
    write(FONT, x + 3, y + CUBBY + 1, f"{column + row * RACK_COLUMNS + 1:02d}", SUN, 1)


def cubby_spot(number: int) -> tuple[int, int]:
    row, column = divmod(number, RACK_COLUMNS)
    return RACK_X + column * (CUBBY + 2) + CUBBY // 2, RACK_Y + row * (CUBBY + 8) + CUBBY - 2


def sorting_wall(filled: int, clock: int) -> None:
    pyxel.cls(INK)
    draw_bricks(LAB_INK, 0, 0, pyxel.width, SORT_DESK_TOP)
    pyxel.rect(RACK_X - 6, RACK_Y - 6, RACK_COLUMNS * (CUBBY + 2) + 10, RACK_ROWS * (CUBBY + 8) + 6, ROOF)
    for number in range(RACK_COLUMNS * RACK_ROWS):
        cubby(number % RACK_COLUMNS, number // RACK_COLUMNS, number < filled)
    pyxel.circ(212, 48, 16, STONE)
    pyxel.circ(212, 48, 14, CREAM)
    pyxel.line(212, 48, 212, 37, INK)
    pyxel.line(212, 48, 220 + clock // 60 % 2, 52, INK)


def sorting_desk() -> None:
    pyxel.rect(0, SORT_DESK_TOP, pyxel.width, pyxel.height - SORT_DESK_TOP, WOOD)
    pyxel.line(0, SORT_DESK_TOP, pyxel.width, SORT_DESK_TOP, SUN)
    pyxel.line(0, SORT_DESK_TOP + 6, pyxel.width, SORT_DESK_TOP + 6, INK)
