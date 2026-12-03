import pyxel

from retrospeedlab.games.zenith_rush.palette import VOID, WHITE
from retrospeedlab.games.zenith_rush.sheet import spot

COLOURS = 16
ANIMATION_FRAMES = 8


def blit(name: str, x: int, y: int) -> None:
    piece = spot(name)
    pyxel.blt(
        x - piece.width // 2, y - piece.height // 2, piece.bank, piece.x, piece.y, piece.width, piece.height, VOID
    )


def blit_scaled(name: str, x: int, y: int, scale: float) -> None:
    piece = spot(name)
    left, top = x - piece.width // 2, y - piece.height // 2
    pyxel.blt(left, top, piece.bank, piece.x, piece.y, piece.width, piece.height, VOID, 0.0, scale)


def blit_white(name: str, x: int, y: int) -> None:
    for colour in range(1, COLOURS):
        pyxel.pal(colour, WHITE)
    blit(name, x, y)
    pyxel.pal()


def blit_tinted(name: str, x: int, y: int, tint: dict[int, int]) -> None:
    for source, target in tint.items():
        pyxel.pal(source, target)
    blit(name, x, y)
    pyxel.pal()


def animation(frame: int, frames: int) -> int:
    return frame // ANIMATION_FRAMES % frames + 1
