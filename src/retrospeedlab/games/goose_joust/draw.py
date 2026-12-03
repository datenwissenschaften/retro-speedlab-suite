import pyxel

from retrospeedlab.games.goose_joust.palette import CLEAR_KEY
from retrospeedlab.games.goose_joust.sheet import FONT, spot
from retrospeedlab.games.goose_joust.tuning import ARENA_WIDTH
from retrospeedlab.games.shared.font import ADVANCE, GLYPH_HEIGHT, GLYPH_WIDTH, cell, glyph_index

ALL_COLORS = 16
WRAP_MARGIN = 20
HALO_OFFSETS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def sprite(name: str, x: int, y: int, flipped: bool) -> None:
    placement = spot(name)
    width = -placement.width if flipped else placement.width
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, width, placement.height, CLEAR_KEY)


def wrapped_sprite(name: str, x: int, y: int, flipped: bool) -> None:
    sprite(name, x, y, flipped)
    if x < WRAP_MARGIN:
        sprite(name, x + ARENA_WIDTH, y, flipped)
    elif x > ARENA_WIDTH - WRAP_MARGIN - spot(name).width:
        sprite(name, x - ARENA_WIDTH, y, flipped)


def haloed_sprite(name: str, x: int, y: int, flipped: bool, halo: int | None) -> None:
    if halo is not None:
        tinted(halo)
        for dx, dy in HALO_OFFSETS:
            wrapped_sprite(name, x + dx, y + dy, flipped)
        pyxel.pal()
    wrapped_sprite(name, x, y, flipped)


def scaled_sprite(name: str, x: int, y: int, scale: int, flipped: bool) -> None:
    placement = spot(name)
    width = -placement.width if flipped else placement.width
    left = x + (scale - 1) * placement.width // 2
    top = y + (scale - 1) * placement.height // 2
    pyxel.blt(left, top, placement.bank, placement.x, placement.y, width, placement.height, CLEAR_KEY, 0, scale)


def tinted(color: int) -> None:
    for source in range(ALL_COLORS):
        pyxel.pal(source, color)


def faded(alpha: float) -> None:
    pyxel.dither(max(0.0, min(1.0, alpha)))


def solid() -> None:
    pyxel.dither(1.0)


def glow(x: int, y: int, radius: int, color: int, alpha: float) -> None:
    faded(alpha)
    pyxel.circ(x, y, radius, color)
    solid()


def band(top: int, bottom: int, color: int, blend: int) -> None:
    pyxel.rect(0, top, ARENA_WIDTH, bottom - top, color)
    faded(0.5)
    pyxel.rect(0, bottom, ARENA_WIDTH, blend, color)
    solid()


def big_glyph(character: str, x: int, y: int, color: int, scale: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    pyxel.pal(1, color)
    left = x + (scale - 1) * GLYPH_WIDTH // 2
    top = y + (scale - 1) * GLYPH_HEIGHT // 2
    pyxel.blt(left, top, FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, 0, 0, scale)
    pyxel.pal()


def big_width(text: str, scale: int) -> int:
    return len(text) * ADVANCE * scale - scale
