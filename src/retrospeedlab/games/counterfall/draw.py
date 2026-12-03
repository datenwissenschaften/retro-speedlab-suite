import pyxel

from retrospeedlab.games.counterfall.palette import CLEAR_KEY
from retrospeedlab.games.counterfall.sheet import spot


def sprite(name: str, x: int, y: int, mirrored: bool, upside_down: bool, turn: int) -> None:
    placement = spot(name)
    width = -placement.width if mirrored else placement.width
    height = -placement.height if upside_down else placement.height
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, width, height, CLEAR_KEY, turn)


def tile(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height)


def recolor(pairs: tuple[tuple[int, int], ...]) -> None:
    for source, target in pairs:
        pyxel.pal(source, target)


def glow(x: int, y: int, radius: int, color: int, alpha: float) -> None:
    pyxel.dither(alpha)
    pyxel.circ(x, y, radius, color)
    pyxel.dither(1.0)
