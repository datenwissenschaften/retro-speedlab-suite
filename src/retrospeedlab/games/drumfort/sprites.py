import pyxel

from retrospeedlab.games.drumfort.palette import CREAM, INK
from retrospeedlab.games.drumfort.sheet import spot

COLOURS = 16
ANIMATION_FRAMES = 8


def blit(name: str, x: int, y: int) -> None:
    piece = spot(name)
    pyxel.blt(x - piece.width // 2, y - piece.height // 2, piece.bank, piece.x, piece.y, piece.width, piece.height, INK)


def blit_foot(name: str, x: int, foot: int) -> None:
    piece = spot(name)
    pyxel.blt(x - piece.width // 2, foot - piece.height, piece.bank, piece.x, piece.y, piece.width, piece.height, INK)


def blit_scaled(name: str, x: int, y: int, scale: float) -> None:
    piece = spot(name)
    left, top = x - piece.width // 2, y - piece.height // 2
    pyxel.blt(left, top, piece.bank, piece.x, piece.y, piece.width, piece.height, INK, 0.0, scale)


def tinted(colour: int) -> None:
    for source in range(1, COLOURS):
        pyxel.pal(source, colour)


def blit_foot_white(name: str, x: int, foot: int) -> None:
    blit_foot_shade(name, x, foot, CREAM)


def blit_foot_shade(name: str, x: int, foot: int, colour: int) -> None:
    tinted(colour)
    blit_foot(name, x, foot)
    pyxel.pal()


def animation(frame: int, frames: int) -> int:
    return frame // ANIMATION_FRAMES % frames + 1
