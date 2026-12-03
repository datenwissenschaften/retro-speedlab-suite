import pyxel

from retrospeedlab.games.deepset.palette import CLEAR_KEY
from retrospeedlab.games.deepset.sheet import spot


def sprite(name: str, x: int, y: int, mirrored: bool) -> None:
    placement = spot(name)
    width = -placement.width if mirrored else placement.width
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, width, placement.height, CLEAR_KEY)


def sprite_rows(name: str, x: int, y: int, rows: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, rows, CLEAR_KEY)


def tile(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)


def recolor(pairs: tuple[tuple[int, int], ...]) -> None:
    for source, target in pairs:
        pyxel.pal(source, target)


def silhouette(color: int) -> None:
    for source in range(16):
        pyxel.pal(source, color)


def glow(x: int, y: int, radius: int, color: int, alpha: float) -> None:
    pyxel.dither(alpha)
    pyxel.circ(x, y, radius, color)
    pyxel.dither(1.0)
