import pyxel

from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.backdrop import draw_curve, draw_drum_end, draw_stave
from retrospeedlab.games.drumfort.cast import DEFENDERS
from retrospeedlab.games.drumfort.codes import BULWARK, CORKER, FUSE, SPARKER, WINDER
from retrospeedlab.games.drumfort.drum import lane_of_row, slot, turn_offset
from retrospeedlab.games.drumfort.grid import (
    COLUMNS,
    FOOT,
    GRID_BOTTOM,
    GRID_LEFT,
    GRID_RIGHT,
    GRID_TOP,
    LANE_HEIGHT,
    LANES,
    TILE_WIDTH,
    column_center,
    column_left,
    lane_top,
)
from retrospeedlab.games.drumfort.palette import BRASS, BRONZE, CREAM, GOLD, NIGHT, RUST
from retrospeedlab.games.drumfort.sprites import blit_foot, blit_foot_white
from retrospeedlab.games.drumfort.themes import Theme
from retrospeedlab.games.shared.ram import word

DRUM_SPAN = LANES * LANE_HEIGHT
RAIL_DROP = 33
RIVET_STEP = 12
SOCKET_RISE = 2
BRACKET = 5
NAMES = {WINDER: "Winder", CORKER: "Corker", BULWARK: "Bulwark", SPARKER: "Sparker", FUSE: "Fuse"}
WALL_THIRDS = 3
CORNERS = ((0, 0, 1, 1), (1, 0, -1, 1), (0, 1, 1, -1), (1, 1, -1, -1))


def defender_frame(ram: bytes, base: int, frame: int) -> str:
    kind, aux = ram[base + at.DEFENDER_KIND], ram[base + at.DEFENDER_AUX]
    name = NAMES[kind]
    if kind == BULWARK:
        health = word(ram, base + at.DEFENDER_HP) * WALL_THIRDS // DEFENDERS[BULWARK].hp
        return f"{name} {WALL_THIRDS - min(WALL_THIRDS - 1, health)}"
    if kind == FUSE:
        return f"{name} {frame // 4 % 2 + 1}"
    if kind == WINDER:
        return f"{name} {2 if aux or frame // 20 % 6 == 0 else 1}"
    return f"{name} {2 if aux else 1}"


def draw_defender(ram: bytes, base: int, x: int, foot: int, frame: int) -> None:
    name = defender_frame(ram, base, frame)
    flashing = ram[base + at.DEFENDER_FLASH] and frame % 4 < 2
    lit = ram[base + at.DEFENDER_KIND] == FUSE and ram[base + at.DEFENDER_AUX] and frame % 6 < 3
    if flashing or lit:
        blit_foot_white(name, x, foot)
        return
    blit_foot(name, x, foot)


def draw_row(ram: bytes, row: int, top: int, frame: int) -> None:
    rail = top + RAIL_DROP
    pyxel.rect(GRID_LEFT, rail, GRID_RIGHT - GRID_LEFT, 2, BRONZE)
    pyxel.line(GRID_LEFT, rail, GRID_RIGHT - 1, rail, BRASS)
    for x in range(GRID_LEFT + RIVET_STEP // 2, GRID_RIGHT, RIVET_STEP):
        pyxel.pset(x, rail + 1, GOLD)
    for column in range(COLUMNS):
        blit_foot("Socket", column_center(column), top + FOOT + SOCKET_RISE)
        base = slot(row, column)
        if ram[base + at.DEFENDER_KIND]:
            draw_defender(ram, base, column_center(column), top + FOOT, frame)


def row_tops(ram: bytes, row: int) -> list[int]:
    top = lane_top(lane_of_row(ram, row)) + turn_offset(ram)
    return [
        shifted for shifted in (top - DRUM_SPAN, top, top + DRUM_SPAN) if GRID_TOP - LANE_HEIGHT < shifted < GRID_BOTTOM
    ]


def draw_drum(ram: bytes, theme: Theme, frame: int) -> None:
    pyxel.clip(GRID_LEFT, GRID_TOP, GRID_RIGHT - GRID_LEFT, GRID_BOTTOM - GRID_TOP)
    for row in range(LANES):
        for top in row_tops(ram, row):
            draw_stave(theme, row, top)
    draw_curve()
    for row in range(LANES):
        for top in row_tops(ram, row):
            draw_row(ram, row, top, frame)
    pyxel.clip()
    draw_drum_end(theme)


def bracket(x: int, y: int, width: int, height: int, colour: int) -> None:
    for right, low, step_x, step_y in CORNERS:
        corner_x, corner_y = x + right * (width - 1), y + low * (height - 1)
        pyxel.line(corner_x, corner_y, corner_x + step_x * BRACKET, corner_y, colour)
        pyxel.line(corner_x, corner_y, corner_x, corner_y + step_y * BRACKET, colour)


def draw_cursor(ram: bytes, frame: int, ghost: str, affordable: bool) -> None:
    lane, column = ram[at.CURSOR_LANE], ram[at.CURSOR_COLUMN]
    x, y = column_left(column), lane_top(lane)
    if ghost:
        pyxel.dither(0.5)
        blit_foot(ghost, column_center(column), y + FOOT)
        pyxel.dither(1.0)
    blink = CREAM if frame % 20 < 10 else GOLD
    colour = RUST if ram[at.DENY] else blink if affordable else BRONZE
    bracket(x, y, TILE_WIDTH, LANE_HEIGHT, NIGHT)
    bracket(x + 1, y + 1, TILE_WIDTH - 2, LANE_HEIGHT - 2, colour)
