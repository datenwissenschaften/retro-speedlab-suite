import pyxel

from retrospeedlab.games.hailward.draw import Point, glow
from retrospeedlab.games.hailward.palette import AMBER, FOAM, LAMP
from retrospeedlab.games.hailward.trig import UNIT, direction
from retrospeedlab.games.hailward.tuning import FLASH_FRAMES, FLASH_SPREAD, FOCUS_STEPS, LANTERN_X, LANTERN_Y, SPREADS

LENGTH = 420
NEAR = 150
CLOSE = 60
LENS = 3


def edge(dx: int, dy: int, spread: int, side: int, length: int) -> Point:
    ex, ey = dx - side * dy * spread // UNIT, dy + side * dx * spread // UNIT
    return LANTERN_X + ex * length / UNIT, LANTERN_Y + ey * length / UNIT


def cone(dx: int, dy: int, spread: int, color: int, alpha: float) -> None:
    for length, boost in ((LENGTH, 0.0), (NEAR, 0.15), (CLOSE, 0.3)):
        left, right = edge(dx, dy, spread, -1, length), edge(dx, dy, spread, 1, length)
        pyxel.dither(min(1.0, alpha + boost))
        pyxel.tri(LANTERN_X, LANTERN_Y, left[0], left[1], right[0], right[1], color)
    pyxel.dither(1.0)


def draw_beam(angle: int, focus: int, flash: int) -> None:
    dx, dy = direction(angle)
    spread = SPREADS[focus]
    sharp = focus / FOCUS_STEPS
    if flash:
        cone(dx, dy, FLASH_SPREAD, LAMP, 0.25 + 0.5 * flash / FLASH_FRAMES)
    cone(dx, dy, spread * 3 // 2, AMBER, 0.12)
    cone(dx, dy, spread, LAMP, 0.3 + 0.25 * sharp)
    cone(dx, dy, max(2, spread // 3), FOAM if focus else LAMP, 0.35 + 0.5 * sharp)


def draw_lens(angle: int, focus: int, clock: int) -> None:
    dx, dy = direction(angle)
    glow(LANTERN_X, LANTERN_Y, 16 + clock // 4 % 2, AMBER, 0.15)
    glow(LANTERN_X, LANTERN_Y, 9 + focus, LAMP, 0.35)
    pyxel.circ(LANTERN_X + dx * 2 // UNIT, LANTERN_Y + dy * 2 // UNIT, LENS, FOAM)
