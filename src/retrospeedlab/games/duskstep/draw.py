import pyxel

from retrospeedlab.games.duskstep.palette import CLEAR_KEY, INK, MIDNIGHT_SHADES
from retrospeedlab.games.duskstep.sheet import FONT, spot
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


def sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)


def midnight_inks() -> None:
    for color, shade in MIDNIGHT_SHADES.items():
        pyxel.pal(color, shade)


def tile(name: str, x: int, y: int, midnight: bool) -> None:
    if midnight:
        midnight_inks()
    sprite(name, x, y)
    pyxel.pal()


def tinted(name: str, x: int, y: int, color: int) -> None:
    for each in range(1, 16):
        pyxel.pal(each, color)
    sprite(name, x, y)
    pyxel.pal()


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
