import pyxel

from retrospeedlab.games.shared.lab import draw_steam
from retrospeedlab.games.sluicewell.canal import LAB_INK
from retrospeedlab.games.sluicewell.cast import CLOSE, blit
from retrospeedlab.games.sluicewell.narrowboat import lace
from retrospeedlab.games.sluicewell.palette import (
    BRICK,
    FERN,
    FOAM,
    INK,
    MIST,
    MOSS,
    NIGHT,
    RUST,
    SAND,
    SLATE,
    TIMBER,
)

SILL_X, SILL_Y, SILL_WIDTH, SILL_HEIGHT = 56, 70, 120, 84
PANEL_BOTTOM = 196
DOT_IN_WINDOW, BISCUIT_PEEKS, SIP_EVERY = (112, 154), 70, 60
SUNSET = (RUST, SAND)


def cabin_side(lit: bool, clock: int) -> None:
    pyxel.rect(0, SILL_Y - 26, pyxel.width, 10, SLATE)
    pyxel.rect(0, SILL_Y - 16, pyxel.width, PANEL_BOTTOM - SILL_Y + 16, FERN)
    pyxel.rect(0, PANEL_BOTTOM - 8, pyxel.width, 8, BRICK)
    pyxel.rect(0, PANEL_BOTTOM, pyxel.width, pyxel.height - PANEL_BOTTOM, INK)
    for x in (20, 236):
        pyxel.circ(x, 120, 9, BRICK)
        pyxel.circ(x, 120, 4, RUST)
        pyxel.circ(x, 120, 1, SAND)
    pyxel.rect(SILL_X - 4, SILL_Y - 4, SILL_WIDTH + 8, SILL_HEIGHT + 8, INK)
    pyxel.rect(SILL_X, SILL_Y, SILL_WIDTH, SILL_HEIGHT, SAND if lit else NIGHT)
    pyxel.dither(0.4)
    pyxel.rect(SILL_X, SILL_Y, SILL_WIDTH, SILL_HEIGHT, RUST)
    pyxel.dither(1.0)


def curtains(clock: int) -> None:
    sway = round(pyxel.sin(clock * 3) * 2)
    for side, edge in ((SILL_X, 1), (SILL_X + SILL_WIDTH - 26, -1)):
        pyxel.rect(side, SILL_Y, 26, SILL_HEIGHT, FOAM)
        for y in range(SILL_Y + 2, SILL_Y + SILL_HEIGHT, 6):
            hem = side + (25 if edge > 0 else 0) + edge * (1 + sway * (y - SILL_Y) // SILL_HEIGHT)
            pyxel.pset(hem, y, FOAM)
            pyxel.pset(side + 6 + y % 12, y + 2, MIST)
    lace(SILL_X, SILL_Y, SILL_WIDTH)
    pyxel.rect(SILL_X - 8, SILL_Y + SILL_HEIGHT + 2, SILL_WIDTH + 16, 4, TIMBER)


def teatime(clock: int) -> None:
    pyxel.cls(SUNSET[1])
    for band, color in enumerate(SUNSET):
        pyxel.dither(0.5)
        pyxel.rect(0, band * 22, pyxel.width, 22, color)
        pyxel.dither(1.0)
    cabin_side(True, clock)
    pyxel.clip(56, 70, 120, 84)
    sip = clock % SIP_EVERY < SIP_EVERY // 3
    blit("Dot", DOT_IN_WINDOW[0], DOT_IN_WINDOW[1], False, CLOSE)
    mug = (DOT_IN_WINDOW[0] - 26, DOT_IN_WINDOW[1] - 24 - sip * 10)
    pyxel.rect(mug[0] - 3, mug[1] + 2, 3, 6, FOAM)
    pyxel.rect(mug[0] - 2, mug[1] + 3, 1, 4, BRICK)
    pyxel.rect(*mug, 10, 11, BRICK)
    pyxel.rect(mug[0], mug[1], 10, 2, FOAM)
    for wisp in range(6):
        sway = round(pyxel.sin(clock * 6 + wisp * 50) * 2)
        pyxel.pset(mug[0] + 4 + sway, mug[1] - 3 - wisp * 3, FOAM)
    if clock >= BISCUIT_PEEKS:
        peek = min(30, (clock - BISCUIT_PEEKS) * 2)
        blit("Biscuit wag" if clock // 8 % 2 else "Biscuit", 150, 154 + 30 - peek, True, CLOSE)
    pyxel.clip()
    curtains(clock)
    pyxel.rect(200, 20, 8, 24, INK)
    pyxel.rect(198, 26, 12, 3, SAND)
    draw_steam(204, 18, clock, LAB_INK)
    for petal in range(5):
        pyxel.circ(28 + petal * 6, 36 - petal % 2 * 4, 3, BRICK)
    pyxel.rect(24, 40, 34, 4, TIMBER)
    pyxel.line(30, 36, 50, 36, MOSS)
