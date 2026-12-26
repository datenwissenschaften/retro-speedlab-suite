import pyxel

from retrospeedlab.games.shared.font import write
from retrospeedlab.games.sluicewell.canal import bank, lock_house, rain, storm, water
from retrospeedlab.games.sluicewell.cast import FIGURE, PROP, blit
from retrospeedlab.games.sluicewell.narrowboat import bob
from retrospeedlab.games.sluicewell.palette import FOAM, INK, MIST, MOSS, SLATE, SPRAY, STEEL, TIMBER
from retrospeedlab.games.sluicewell.sheet import FONT

STONE_W, STONE_H = 32, 18
GAUGE_X, GAUGE_TOP, MARK = 196, 52, 24
FLOOD_LOW, FLOOD_HIGH, FLOOD_FRAMES = 196, 92, 170
BANK_TOP, WREN_X, SHOUT_FROM, SHOUT_TO, DOT_WAVES = 150, 84, 36, 150, 110
FAR_BOAT, FAR_WATER = 202, 166


def wall_stones(clock: int) -> None:
    pyxel.cls(SLATE)
    for row, y in enumerate(range(0, pyxel.height, STONE_H)):
        for x in range(-(row % 2) * STONE_W // 2, pyxel.width, STONE_W):
            pyxel.rect(x + 1, y + 1, STONE_W - 2, STONE_H - 2, STEEL)
            pyxel.line(x + 1, y + 1, x + STONE_W - 3, y + 1, MIST)
            if (x + y) % 5 == 0:
                pyxel.rect(x + 4, y + STONE_H - 5, 8, 3, MOSS)


def rising(clock: int) -> None:
    wall_stones(clock)
    pyxel.rect(GAUGE_X, GAUGE_TOP, 22, FLOOD_LOW - GAUGE_TOP, FOAM)
    for mark in range(6):
        y = FLOOD_LOW - 12 - mark * MARK
        pyxel.rect(GAUGE_X + 2, y, 10, 3, INK)
        write(FONT, GAUGE_X + 14, y - 2, str(mark + 1), INK, 1)
    surface = FLOOD_LOW - (FLOOD_LOW - FLOOD_HIGH) * min(clock, FLOOD_FRAMES) // FLOOD_FRAMES
    water(surface, clock, 4)
    drift = 30 + clock
    pyxel.line(drift, surface - 1, drift + 26, surface - 3, TIMBER)
    for leaf in range(3):
        pyxel.circ(drift + 6 + leaf * 8, surface - 4 - leaf % 2, 2, MOSS)
    for spray in range(8):
        pyxel.pset(spray * 31 % 180 + (clock * 2 + spray * 7) % 12, surface - (clock + spray * 5) % 9, SPRAY)
    rain(clock, 30, pyxel.height)


def shout(clock: int) -> None:
    storm(clock, FAR_WATER, -1)
    bank(BANK_TOP, 0, 128)
    window = lock_house(14, BANK_TOP, True, clock)
    blit("Kettle", window[0] + 8, window[1] + 12, False, PROP)
    shouting = SHOUT_FROM <= clock < SHOUT_TO
    blit("Keeper shout" if shouting else "Keeper", WREN_X, BANK_TOP, False, FIGURE)
    if shouting:
        for ring in range(3):
            reach = (clock - SHOUT_FROM + ring * 12) % 36
            pyxel.dither(1 - reach / 40)
            pyxel.circb(WREN_X + 10 + reach * 2, BANK_TOP - 26, 4 + reach // 2, FOAM)
            pyxel.dither(1.0)
    waterline = FAR_WATER + bob(clock)
    blit("Barge", FAR_BOAT, waterline + 4, False, FIGURE)
    blit("Dot wave" if clock >= DOT_WAVES and clock // 10 % 2 else "Dot", FAR_BOAT - 18, waterline - 6, False, PROP)
    water(FAR_WATER + 2, clock, 6)
    bank(BANK_TOP, 0, 128)
    rain(clock, 46, pyxel.height)
