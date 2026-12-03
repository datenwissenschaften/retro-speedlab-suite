import pyxel

from retrospeedlab.games.blinkwisp.palette import CLEAR_KEY
from retrospeedlab.games.blinkwisp.sheet import spot


def sprite(name: str, x: int, y: int, flipped: bool) -> None:
    placement = spot(name)
    width = -placement.width if flipped else placement.width
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, width, placement.height, CLEAR_KEY)


def scaled_sprite(name: str, x: int, y: int, scale: float, turn: float) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY, turn, scale)


def solid_tile(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height)


def recolor(pairs: tuple[tuple[int, int], ...]) -> None:
    for source, target in pairs:
        pyxel.pal(source, target)


def glow(x: int, y: int, radius: int, color: int, alpha: float) -> None:
    pyxel.dither(alpha)
    pyxel.circ(x, y, radius, color)
    pyxel.dither(1.0)
