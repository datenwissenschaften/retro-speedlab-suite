import pyxel

from retrospeedlab.games.shared.cutscene import Shot
from retrospeedlab.games.windrung.cast import HERO, PROP, balloon, rain
from retrospeedlab.games.windrung.palette import DEEP, GOLD, MIST, NIGHT, PEACH, SLATE, STEEL, STRAW, WHITE
from retrospeedlab.games.windrung.station import outpost, sea

EYE = (128, 112)
ARMS, PUFFS = 3, 34
HORIZON = 150
SUN_X, SUN_TOP, SINK_EVERY = 52, 118, 5
WALL_X, PUFF_ROWS, FLASH_EVERY = 176, 10, 52
GLOW_BANDS = ((0, NIGHT), (40, DEEP), (80, PEACH), (128, STRAW))


def spiral(clock: int, calm: int) -> None:
    for arm in range(ARMS):
        for puff in range(PUFFS):
            reach = calm + puff * 4
            turn = arm * 120 + puff * 11 + clock * 2
            x = EYE[0] + pyxel.cos(turn) * reach * 1.7
            y = EYE[1] + pyxel.sin(turn) * reach * 0.6
            pyxel.circ(x, y, 5 + puff // 3, STEEL if puff % 5 == 0 else SLATE)
            if puff % 5 == 0:
                pyxel.circ(x - 2, y - 2, 2 + puff // 8, MIST)


def storm(clock: int) -> None:
    pyxel.cls(NIGHT)
    pyxel.circ(EYE[0], EYE[1], 22, PEACH)
    spiral(clock, 18)
    sea(160, clock)
    outpost(EYE[0], 160, 1, True, clock)
    if clock % 44 < 3:
        pyxel.line(60, 20, 48, 60, WHITE)
        pyxel.line(48, 60, 58, 70, WHITE)
        pyxel.line(58, 70, 44, 110, GOLD)
    bob = round(pyxel.sin(clock * 5) * 3)
    balloon(26 + clock // 4, 150 + bob, PROP, clock, clock % 30 < 10)
    rain(clock, 0, 200)


def storm_wall(clock: int) -> None:
    for row in range(PUFF_ROWS + 1):
        y = row * HORIZON // PUFF_ROWS
        for column in range(5):
            churn = round(pyxel.sin(clock * 4 + row * 37 + column * 71) * 5)
            x = WALL_X + column * 20 + churn - row % 2 * 8
            pyxel.circ(x, y, 15, STEEL if (row + column) % 4 == 0 else SLATE)
    if clock % FLASH_EVERY < 3:
        pyxel.line(214, 20, 202, 64, WHITE)
        pyxel.line(202, 64, 214, 76, WHITE)
        pyxel.line(214, 76, 198, 120, MIST)


def dusk(clock: int) -> None:
    for top, color in GLOW_BANDS:
        pyxel.rect(0, top, pyxel.width, HORIZON - top, color)
    pyxel.circ(SUN_X, SUN_TOP + clock // SINK_EVERY, 16, GOLD)
    pyxel.circ(SUN_X, SUN_TOP + clock // SINK_EVERY, 11, WHITE)
    storm_wall(clock)
    sea(HORIZON, clock)
    bob = round(pyxel.sin(clock * 5) * 3)
    balloon(64 + clock // 2, 136 + bob, HERO, clock, clock % 40 < 16)


DUSK_SHOT = Shot(
    180,
    dusk,
    (),
    ("BRISA PROMISED: THERE BEFORE DARK.", "THE SUN SETS IN FIVE MINUTES."),
    "T90 Q100 @0 V48 O4 L4 G E C2",
)
