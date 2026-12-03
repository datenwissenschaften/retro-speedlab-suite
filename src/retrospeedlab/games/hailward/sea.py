import pyxel

from retrospeedlab.games.hailward.palette import DEEP, LAMP, SEA, SLATE, SWELL
from retrospeedlab.games.hailward.trig import UNIT
from retrospeedlab.games.hailward.tuning import HORIZON, LANTERN_X, LANTERN_Y, SCREEN_HEIGHT, SCREEN_WIDTH

ROW_GAP = 6
DASH_GAP = 26
GLITTER_ROWS = 7


def draw_sea(clock: int, wind: int) -> None:
    pyxel.rect(0, HORIZON, SCREEN_WIDTH, SCREEN_HEIGHT - HORIZON, DEEP)
    pyxel.rect(0, HORIZON, SCREEN_WIDTH, 6, SEA)
    pyxel.dither(0.5)
    pyxel.rect(0, HORIZON + 6, SCREEN_WIDTH, 8, SEA)
    pyxel.dither(1.0)
    pyxel.line(0, HORIZON, SCREEN_WIDTH, HORIZON, SLATE)
    for row, y in enumerate(range(HORIZON + 4, SCREEN_HEIGHT, ROW_GAP)):
        depth = 1 + row // 3
        offset = (clock * depth // 4 + clock * wind // 16 + row * 17) % DASH_GAP
        color = SWELL if row % 2 else SEA
        for x in range(-DASH_GAP, SCREEN_WIDTH, DASH_GAP):
            pyxel.line(x + offset, y, x + offset + 2 + depth, y, color)


def draw_glitter(dx: int, dy: int, spread: int, clock: int) -> None:
    if dy <= 0:
        return
    for index in range(GLITTER_ROWS):
        y = HORIZON + 6 + index * 11 + clock // 3 % 4
        along = (y - LANTERN_Y) * UNIT // dy
        x = LANTERN_X + along * dx // UNIT
        half = along * spread // UNIT
        if -half < x < SCREEN_WIDTH + half:
            width = max(2, half)
            pyxel.line(x - width + (clock + index * 5) % 5, y, x + width - (clock * 3 + index) % 5, y, LAMP)
