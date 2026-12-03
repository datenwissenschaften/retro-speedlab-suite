import pyxel

from retrospeedlab.games.keytooth.palette import CLEAR_KEY
from retrospeedlab.games.keytooth.sheet import spot
from retrospeedlab.games.keytooth.themes import Recolor

ALL_COLORS = 16


def sprite(name: str, x: int, y: int, flipped: bool) -> None:
    placement = spot(name)
    width = -placement.width if flipped else placement.width
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, width, placement.height, CLEAR_KEY)


def solid_tile(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height)


def recolor(pairs: Recolor) -> None:
    for source, target in pairs:
        pyxel.pal(source, target)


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


def shadow(x: int, y: int, width: int, color: int) -> None:
    faded(0.6)
    pyxel.elli(x - width // 2, y - 2, width, 4, color)
    solid()
