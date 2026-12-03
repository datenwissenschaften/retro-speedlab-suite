import pyxel

from retrospeedlab.games.shared import font
from retrospeedlab.games.shared.font import (
    ADVANCE,
    GLYPH_HEIGHT,
    GLYPH_WIDTH,
    PAPER,
    cell,
    glyph_index,
    text_width,
    write_shadowed,
)
from retrospeedlab.games.tiltknight.geometry import Point
from retrospeedlab.games.tiltknight.palette import BROWN, CLEAR_KEY, INK, MIST, RED, TAN
from retrospeedlab.games.tiltknight.sheet import FONT, spot

CURL_RADIUS = 4
ROLL_TURNS = ((4, 0), (3, 3), (0, 4), (-3, 3), (-4, 0), (-3, -3), (0, -4), (3, -3))


def sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)


def big_sprite(name: str, x: int, y: int, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x + (scale - 1) * width // 2, y + (scale - 1) * height // 2
    pyxel.blt(left, top, placement.bank, placement.x, placement.y, width, height, CLEAR_KEY, 0, scale)


def label(x: int, y: int, text: str, color: int, scale: int) -> None:
    write_shadowed(FONT, x, y, text, (color, INK), scale)


def centered(center: int, y: int, text: str, color: int, scale: int) -> None:
    label(center - text_width(text, scale) // 2, y, text, color, scale)


def thick(start: Point, end: Point, color: int) -> None:
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        pyxel.line(start[0] + dx, start[1] + dy, end[0] + dx, end[1] + dy, color)


def glyph(character: str, spot_xy: Point, color: int, scale: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    offset_x, offset_y = (scale - 1) * GLYPH_WIDTH // 2, (scale - 1) * GLYPH_HEIGHT // 2
    pyxel.pal(font.INK, color)
    pyxel.blt(spot_xy[0] + offset_x, spot_xy[1] + offset_y, FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, PAPER, 0, scale)
    pyxel.pal()


def big_text(center: int, y: int, text: str, colors: tuple[int, int], scale: int) -> None:
    left = center - (len(text) * ADVANCE * scale - scale) // 2
    for index, character in enumerate(text):
        x = left + index * ADVANCE * scale
        glyph(character, (x + scale, y + scale), colors[1], scale)
        glyph(character, (x, y), colors[0], scale)


def curled_tatu(x: int, y: int, turn: int) -> None:
    dx, dy = ROLL_TURNS[turn % len(ROLL_TURNS)]
    pyxel.circ(x, y, CURL_RADIUS, TAN)
    for band in (-2, 0, 2):
        cx, cy = x + dx * band // CURL_RADIUS, y + dy * band // CURL_RADIUS
        pyxel.line(cx - dy * 3 // 4, cy + dx * 3 // 4, cx + dy * 3 // 4, cy - dx * 3 // 4, BROWN)
    pyxel.circb(x, y, CURL_RADIUS, BROWN)
    pyxel.circ(x + dx * 3 // 4, y + dy * 3 // 4, 1, MIST)
    pyxel.pset(x + dx * 5 // 4, y + dy * 5 // 4, RED)
