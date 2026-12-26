import pyxel

from retrospeedlab.games.cinderhook.backdrop import draw_sky
from retrospeedlab.games.cinderhook.draw import glow, recolor
from retrospeedlab.games.cinderhook.palette import (
    BARK,
    BONE,
    CLEAR_KEY,
    CYAN,
    FOG,
    GOLD,
    GREEN,
    INK,
    NIGHT,
    ORANGE,
    PINK,
    RED,
    WOOD,
)
from retrospeedlab.games.cinderhook.props import flame
from retrospeedlab.games.cinderhook.sheet import FONT, spot
from retrospeedlab.games.cinderhook.themes import THEMES
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk

LAB_INK = LabInk(FONT, INK, BARK, NIGHT, GOLD, RED, BONE, FOG, NIGHT, GOLD, WOOD)
PROP, HERO = 1, 2
STRIDE = 5
WALK = ("Flick stride", "Flick stand", "Flick pass", "Flick stand")
KIDS = (((GREEN, PINK), (BARK, GOLD)), ((GREEN, GOLD), (BARK, INK)), ((GREEN, CYAN), (BARK, ORANGE)))
HEAD = 17


def sky(theme: int, clock: int) -> None:
    pyxel.cls(THEMES[theme].sky[0])
    draw_sky(THEMES[theme], clock)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def walker(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, end[0] < start[0], HERO)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def flick(name: str, spot_at: tuple[int, int], flip: bool, scale: int, clock: int, size: int) -> None:
    x, y = spot_at
    glow(x, y - HEAD * scale, size * 3 + 4, ORANGE, 0.2)
    blit(name, x, y, flip, scale)
    flame(x + (scale if flip else -scale), y - HEAD * scale, size, clock)


def flick_move(move: Move, clock: int, size: int) -> None:
    if move.shown(clock):
        flick(move.name(clock), move.place(clock), move.flip, move.scale, clock, size)


def kid(name: str, spot_at: tuple[int, int], flip: bool, look: int) -> None:
    recolor(KIDS[look])
    blit(name, spot_at[0], spot_at[1], flip, HERO)
    pyxel.pal()
