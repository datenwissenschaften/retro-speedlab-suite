import pyxel

from retrospeedlab.games.milkhop.palette import CANAL, CLEAR_KEY, INK, NIGHT, RIPPLE
from retrospeedlab.games.milkhop.sheet import FONT, spot
from retrospeedlab.games.milkhop.tuning import SCREEN_WIDTH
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

RIPPLE_GAP = 22
RIPPLE_LENGTH = 5
RIPPLE_ROWS = (3, 9, 13)


def sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)


def facing(name: str, x: int, y: int, left: bool) -> None:
    placement = spot(name)
    width = -placement.width if left else placement.width
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, width, placement.height, CLEAR_KEY)


def upside_down(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, -placement.height, CLEAR_KEY)


def big_sprite(name: str, x: int, y: int, scale: int) -> None:
    placement = spot(name)
    offset_x, offset_y = (scale - 1) * placement.width // 2, (scale - 1) * placement.height // 2
    pyxel.blt(
        x + offset_x,
        y + offset_y,
        placement.bank,
        placement.x,
        placement.y,
        placement.width,
        placement.height,
        CLEAR_KEY,
        0,
        scale,
    )


def label(x: int, y: int, text: str, color: int, scale: int) -> None:
    write_shadowed(FONT, x, y, text, (color, INK), scale)


def centered(center: int, y: int, text: str, color: int, scale: int) -> None:
    label(center - text_width(text, scale) // 2, y, text, color, scale)


def water(top: int, height: int, drift: int) -> None:
    pyxel.rect(0, top, SCREEN_WIDTH, height, CANAL)
    for index, row in enumerate(RIPPLE_ROWS):
        if row >= height:
            continue
        shift = (drift + index * 9) % RIPPLE_GAP
        for x in range(shift - RIPPLE_GAP, SCREEN_WIDTH, RIPPLE_GAP):
            pyxel.line(x, top + row, x + RIPPLE_LENGTH, top + row, RIPPLE if index % 2 else NIGHT)


def glyph(character: str, spot_xy: tuple[int, int], color: int, scale: int) -> None:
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
