import pyxel

from retrospeedlab.games.scarabogey.palette import CLEAR_KEY
from retrospeedlab.games.scarabogey.sheet import FONT, spot
from retrospeedlab.games.shared.font import GLYPH_HEIGHT, GLYPH_WIDTH, cell, glyph_index


def sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)


def scaled_sprite(name: str, center: tuple[int, int], scale: float) -> None:
    placement = spot(name)
    left, top = center[0] - placement.width // 2, center[1] - placement.height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY, 0, scale
    )


def big_glyph(character: str, x: int, y: int, color: int, scale: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    offset = (scale - 1) * GLYPH_WIDTH // 2, (scale - 1) * GLYPH_HEIGHT // 2
    pyxel.pal(1, color)
    pyxel.blt(x + offset[0], y + offset[1], FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, 0, 0, scale)
    pyxel.pal()
