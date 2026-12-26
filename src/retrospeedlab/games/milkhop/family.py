import pyxel

from retrospeedlab.games.milkhop.cast import blit
from retrospeedlab.games.milkhop.home import DAWN_SKY, FLOOR, MORNING_SKY
from retrospeedlab.games.milkhop.lounge import SOFA_RIGHT, dad, door, parlour
from retrospeedlab.games.milkhop.palette import INK, MILK, MUSTARD, ROSE, STONE, WOOD
from retrospeedlab.games.milkhop.sheet import FONT
from retrospeedlab.games.shared.font import write

TRIES, OUCH, SLUMPS, SIGH = 50, 80, 92, 120
TICK, SLUMP_FROM, SLUMP_TO = 60, 80, 110


def crutches() -> None:
    for top, foot in ((SOFA_RIGHT + 4, SOFA_RIGHT + 16), (SOFA_RIGHT + 12, SOFA_RIGHT + 28)):
        for side in (0, 1):
            pyxel.line(top + side, 92, foot + side, FLOOR - 1, WOOD)
        pyxel.rect(top - 4, 90, 10, 4, STONE)
        pyxel.rect(top + 3, 128, 6, 3, STONE)


def sigh(x: int, y: int, since: int) -> None:
    if not 0 <= since < 40:
        return
    pyxel.dither(1 - since / 40)
    pyxel.circ(x + since // 3, y - since // 4, 2 + since // 8, MILK)
    pyxel.dither(1.0)


def hurt(clock: int) -> None:
    parlour(DAWN_SKY, 354, clock)
    crutches()
    lift = (
        min(6, (clock - TRIES) // 4) if TRIES <= clock < OUCH else max(0, 6 - (clock - OUCH)) if clock < SLUMPS else 0
    )
    dad("Dad", lift)
    if OUCH <= clock < OUCH + 30:
        write(FONT, 96, 92 - (clock - OUCH) % 6 // 3, "!", ROSE, 2)
        for ray in range(4):
            pyxel.line(150 + ray * 4, 146, 154 + ray * 6, 136 - ray % 2 * 4, MUSTARD)
    sigh(130, 118, clock - SIGH)


def thought(since: int) -> None:
    if since < 0:
        return
    for step, (x, y, radius) in enumerate(((140, 104, 2), (147, 96, 3), (155, 86, 4))):
        if since >= step * 8:
            pyxel.circ(x, y, radius, MILK)
            pyxel.circb(x, y, radius, INK)
    if since >= 24:
        pyxel.elli(150, 48, 60, 40, MILK)
        pyxel.ellib(150, 48, 60, 40, INK)
        blit("Mila hopping" if since // 10 % 2 else "Mila", 180, 82 - since // 10 % 2 * 2, False, 1)
        blit("Crate", 180, 62 - since // 10 % 2 * 2, False, 1)


def waiting(clock: int) -> None:
    parlour(MORNING_SKY, 364 if clock < TICK else 365, clock)
    door(False)
    leaning = clock < SLUMP_FROM and clock // 30 % 2
    dad("Dad", 1 if leaning else 0)
    sigh(130, 118, clock - SLUMP_FROM)
    thought(clock - SLUMP_TO)
