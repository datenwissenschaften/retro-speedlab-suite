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
from retrospeedlab.games.sluicewell.palette import CLEAR_KEY, INK, NIGHT, SLATE, SPRAY, STONE_COLORS
from retrospeedlab.games.sluicewell.sheet import FONT, block_name, spot
from retrospeedlab.games.sluicewell.tuning import CELL, SCREEN_HEIGHT, SCREEN_WIDTH, WELL_LEFT, WELL_TOP

BRICK_HEIGHT, BRICK_WIDTH = 8, 16
SHADOW = INK


def sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)


def block(cell: int, x: int, y: int) -> None:
    sprite(block_name(cell), x, y)


def wet_block(cell: int, x: int, y: int) -> None:
    pyxel.pal(STONE_COLORS[cell - 1][1], SPRAY)
    sprite(block_name(cell), x, y)
    pyxel.pal()


def mini_block(cell: int, x: int, y: int, size: int) -> None:
    base, light, dark = STONE_COLORS[cell - 1]
    pyxel.rect(x, y, size, size, base)
    pyxel.line(x, y, x + size - 1, y, light)
    pyxel.line(x, y, x, y + size - 1, light)
    pyxel.line(x + 1, y + size - 1, x + size - 1, y + size - 1, dark)
    pyxel.line(x + size - 1, y + 1, x + size - 1, y + size - 1, dark)


def cell_x(column: int) -> int:
    return WELL_LEFT + column * CELL


def cell_y(row: int) -> int:
    return WELL_TOP + row * CELL


def label(x: int, y: int, text: str, color: int, scale: int) -> None:
    write_shadowed(FONT, x, y, text, (color, SHADOW), scale)


def centered(center: int, y: int, text: str, color: int, scale: int) -> None:
    label(center - text_width(text, scale) // 2, y, text, color, scale)


def masonry() -> None:
    pyxel.cls(NIGHT)
    for y in range(0, SCREEN_HEIGHT, BRICK_HEIGHT):
        pyxel.line(0, y, SCREEN_WIDTH, y, SLATE)
        offset = BRICK_WIDTH // 2 if y // BRICK_HEIGHT % 2 else 0
        for x in range(offset, SCREEN_WIDTH, BRICK_WIDTH):
            pyxel.line(x, y, x, y + BRICK_HEIGHT - 1, SLATE)


def faded(alpha: float) -> None:
    pyxel.dither(max(0.0, min(1.0, alpha)))


def solid() -> None:
    pyxel.dither(1.0)


def glyph(character: str, spot: tuple[int, int], color: int, scale: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    offset_x, offset_y = (scale - 1) * GLYPH_WIDTH // 2, (scale - 1) * GLYPH_HEIGHT // 2
    pyxel.pal(font.INK, color)
    pyxel.blt(spot[0] + offset_x, spot[1] + offset_y, FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, PAPER, 0, scale)
    pyxel.pal()


def big_text(center: int, y: int, text: str, colors: tuple[int, int], scale: int) -> None:
    left = center - (len(text) * ADVANCE * scale - scale) // 2
    for index, character in enumerate(text):
        x = left + index * ADVANCE * scale
        glyph(character, (x + scale, y + scale), colors[1], scale)
        glyph(character, (x, y), colors[0], scale)
