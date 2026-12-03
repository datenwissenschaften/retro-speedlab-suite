import pyxel

from retrospeedlab.games.hushbeat.codes import CASE, EXIT, PILLAR, RUG, SHADOW, WALL
from retrospeedlab.games.hushbeat.draw import cell_origin, faded, solid, sprite
from retrospeedlab.games.hushbeat.grid import Room
from retrospeedlab.games.hushbeat.palette import BONE, GOLD, GREEN, INK, LIME, NIGHT, RED, SLATE, WOOD
from retrospeedlab.games.hushbeat.themes import Theme
from retrospeedlab.games.hushbeat.tuning import COLUMNS, ROWS, TILE

FACE_TOP = 5
BASEBOARD = 2
STRIPE_EVERY = 4
PLANK_HEIGHT = 8
JOINT_EVERY = 3
LIGHT_RADIUS = 2


def tile_at(room: Room, column: int, row: int) -> int:
    if not (0 <= column < COLUMNS and 0 <= row < ROWS):
        return WALL
    return room.tiles[row * COLUMNS + column]


def draw_floor(theme: Theme, cell: int) -> None:
    x, y = cell_origin(cell)
    column, row = cell % COLUMNS, cell // COLUMNS
    if theme.planks:
        pyxel.rect(x, y, TILE, TILE, theme.floor[0])
        for line in range(0, TILE, PLANK_HEIGHT):
            pyxel.line(x, y + line, x + TILE - 1, y + line, theme.floor[1])
            if (column + row * 2 + line // PLANK_HEIGHT) % JOINT_EVERY == 0:
                joint = x + (row * 5 + line * 3) % TILE
                pyxel.line(joint, y + line, joint, y + line + PLANK_HEIGHT - 1, theme.floor[1])
        return
    pyxel.rect(x, y, TILE, TILE, theme.floor[(column + row) % 2])
    pyxel.pset(x + 1, y + 1, theme.floor[(column + row + 1) % 2])


def draw_rug(room: Room, theme: Theme, cell: int) -> None:
    x, y = cell_origin(cell)
    column, row = cell % COLUMNS, cell // COLUMNS
    pyxel.rect(x, y, TILE, TILE, theme.rug[0])
    if (column + row) % 2:
        pyxel.rect(x + 6, y + 6, 4, 4, theme.rug[1])
    for dx, dy, x1, y1, x2, y2 in rims(x, y):
        if tile_at(room, column + dx, row + dy) != RUG:
            pyxel.line(x1, y1, x2, y2, theme.rug[1])


def draw_wall(room: Room, theme: Theme, cell: int) -> None:
    x, y = cell_origin(cell)
    column, row = cell % COLUMNS, cell // COLUMNS
    pyxel.rect(x, y, TILE, TILE, theme.wall_top)
    below = tile_at(room, column, row + 1)
    if below not in (WALL, EXIT) and row + 1 < ROWS:
        pyxel.rect(x, y + FACE_TOP, TILE, TILE - FACE_TOP, theme.wall_face[0])
        for stripe in range(x + 1, x + TILE, STRIPE_EVERY):
            pyxel.line(stripe, y + FACE_TOP + 2, stripe, y + TILE - BASEBOARD - 1, theme.wall_face[1])
        pyxel.line(x, y + FACE_TOP, x + TILE - 1, y + FACE_TOP, theme.trim)
        pyxel.rect(x, y + TILE - BASEBOARD, TILE, BASEBOARD, NIGHT)
        return
    pyxel.rect(x + 1, y + 1, TILE - 2, TILE - 2, NIGHT)
    for dx, dy, x1, y1, x2, y2 in rims(x, y):
        if tile_at(room, column + dx, row + dy) not in (WALL, EXIT):
            pyxel.line(x1, y1, x2, y2, SLATE)


def rims(x: int, y: int) -> tuple[tuple[int, int, int, int, int, int], ...]:
    right, bottom = x + TILE - 1, y + TILE - 1
    return (
        (-1, 0, x, y, x, bottom),
        (1, 0, right, y, right, bottom),
        (0, -1, x, y, right, y),
        (0, 1, x, bottom, right, bottom),
    )


def draw_exit(cell: int, unlocked: bool, frame: int) -> None:
    x, y = cell_origin(cell)
    pyxel.rect(x, y, TILE, TILE, WOOD if not unlocked else INK)
    pyxel.rectb(x, y, TILE, TILE, GOLD)
    if not unlocked:
        for bar in range(x + 3, x + TILE - 2, 4):
            pyxel.line(bar, y + 1, bar, y + TILE - 2, NIGHT)
        pyxel.rect(x + 6, y + 6, 4, 5, SLATE)
        pyxel.pset(x + 7, y + 8, RED)
        return
    pyxel.circ(x + 8, y + 8, LIGHT_RADIUS + frame // 8 % 2, GREEN)
    pyxel.circ(x + 8, y + 8, LIGHT_RADIUS - 1, LIME)
    faded(0.4)
    pyxel.rect(x - 2, y - 2, TILE + 4, TILE + 4, LIME)
    solid()


def draw_start(theme: Theme, cell: int) -> None:
    x, y = cell_origin(cell)
    pyxel.rect(x + 2, y + 3, TILE - 4, TILE - 6, theme.rug[0])
    pyxel.rectb(x + 2, y + 3, TILE - 4, TILE - 6, theme.rug[1])
    pyxel.line(x + 4, y + 8, x + TILE - 5, y + 8, BONE)


def draw_tile(room: Room, theme: Theme, cell: int) -> None:
    code = room.tiles[cell]
    if code == WALL:
        draw_wall(room, theme, cell)
        return
    if code == RUG:
        draw_rug(room, theme, cell)
        return
    draw_floor(theme, cell)
    x, y = cell_origin(cell)
    if code == CASE:
        sprite("Case", x, y, False)
    elif code == SHADOW:
        sprite(theme.shade, x, y, False)


def draw_props(room: Room, theme: Theme, skipped: frozenset[int]) -> None:
    for cell, code in enumerate(room.tiles):
        if code == PILLAR and cell not in skipped:
            x, y = cell_origin(cell)
            sprite(theme.pillar, x, y, False)


def draw_scenery(room: Room, theme: Theme, unlocked: bool, frame: int) -> None:
    for cell in range(len(room.tiles)):
        if room.tiles[cell] != EXIT:
            draw_tile(room, theme, cell)
    draw_start(theme, room.start)
    draw_exit(room.exit, unlocked, frame)
