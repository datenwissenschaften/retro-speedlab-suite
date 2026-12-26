import pyxel

from retrospeedlab.games.sluicewell.canal import bank, gate, lock_house, rain, storm, water
from retrospeedlab.games.sluicewell.cast import FIGURE, PROP, blit, notes
from retrospeedlab.games.sluicewell.flood import wall_stones
from retrospeedlab.games.sluicewell.narrowboat import bob
from retrospeedlab.games.sluicewell.palette import (
    BRICK,
    FERN,
    FOAM,
    INK,
    MIST,
    NIGHT,
    RIVER,
    RUST,
    SAND,
    SLATE,
    SPRAY,
)

GATE_LEFT, GATE_RIGHT, GATE_TOP, GATE_BOTTOM, GATE_WIDTH = 64, 192, 86, 178, 64
OPENS, OPEN = 20, 100
DECK, LANTERN, HUG = 176, (162, 116), 4
WHISTLE_FROM, HOUSE_GROUND, FAR_BOAT, FAR_WATER, DOT_LOOKS = 24, 132, 206, 156, 120


def flood_gate(clock: int) -> None:
    wall_stones(clock)
    pyxel.rect(GATE_LEFT, GATE_TOP, GATE_RIGHT - GATE_LEFT, pyxel.height - GATE_TOP, INK)
    done = max(0, min(OPEN - OPENS, clock - OPENS))
    width = GATE_WIDTH - (GATE_WIDTH - 10) * done // (OPEN - OPENS)
    gap = (GATE_LEFT + width, GATE_RIGHT - width)
    for x in range(gap[0], gap[1]):
        shade = (x * 5 + clock * 6 + (x * x) % 11) % 18
        pyxel.line(x, GATE_TOP + 4, x, GATE_BOTTOM, FOAM if shade < 4 else SPRAY if shade < 11 else RIVER)
    gate(GATE_LEFT, GATE_TOP, GATE_BOTTOM, width)
    gate(GATE_RIGHT - width, GATE_TOP, GATE_BOTTOM, width)
    water(GATE_BOTTOM, clock, 12)
    for foam in range(10):
        pyxel.circ(gap[0] + foam * (gap[1] - gap[0]) // 10, GATE_BOTTOM + (clock + foam) % 4, 4, FOAM)
    pyxel.rect(0, GATE_TOP, GATE_LEFT, 4, MIST)
    pyxel.rect(GATE_RIGHT, GATE_TOP, pyxel.width - GATE_RIGHT, 4, MIST)
    cheering = clock >= OPEN - 20 and clock // 10 % 2
    blit("Keeper cheer" if cheering else "Keeper", 34, GATE_TOP, False, FIGURE)
    rain(clock, max(0, 30 - clock // 6), pyxel.height)


def dark_deck(clock: int) -> None:
    pyxel.cls(INK)
    pyxel.rect(0, 40, pyxel.width, DECK - 40, NIGHT)
    pyxel.rect(20, 96, 216, DECK - 96, FERN)
    pyxel.rect(16, 92, 224, 4, SLATE)
    pyxel.rect(20, 100, 216, 2, BRICK)
    for x in (40, 196):
        pyxel.circ(x, 132, 8, BRICK)
        pyxel.circ(x, 132, 3, SAND)
    pyxel.dither(0.25 + 0.08 * (clock // 9 % 2))
    pyxel.circ(*LANTERN, 22, SAND)
    pyxel.dither(1.0)
    pyxel.line(LANTERN[0], 96, LANTERN[0], LANTERN[1] - 6, INK)
    pyxel.rect(LANTERN[0] - 4, LANTERN[1] - 6, 9, 11, RUST)
    pyxel.rect(LANTERN[0] - 2, LANTERN[1] - 4, 5, 7, SAND)
    pyxel.rect(0, DECK, pyxel.width, pyxel.height - DECK, SLATE)
    for y in range(DECK + 6, pyxel.height, 6):
        pyxel.line(0, y, pyxel.width, y, NIGHT)
    blit("Dot hug", 112, DECK + (clock // 50 % 2), False, HUG)
    rain(clock, 50, pyxel.height)


def whistle(clock: int) -> None:
    storm(clock, FAR_WATER, -1)
    bank(HOUSE_GROUND, 0, 92)
    window = lock_house(18, HOUSE_GROUND, True, clock)
    singing = clock >= WHISTLE_FROM and clock // 4 % 2
    blit("Kettle sing" if singing else "Kettle", window[0] + 8, window[1] + 12, False, PROP)
    notes((window[0] + 16, window[1]), 150, clock - WHISTLE_FROM, 22)
    waterline = FAR_WATER + bob(clock)
    blit("Barge", FAR_BOAT, waterline + 4, False, FIGURE)
    blit("Dot wave" if clock >= DOT_LOOKS else "Dot", FAR_BOAT - 18, waterline - 6, clock < DOT_LOOKS, PROP)
    water(FAR_WATER + 2, clock, 3)
    rain(clock, max(4, 30 - clock // 6), pyxel.height)
