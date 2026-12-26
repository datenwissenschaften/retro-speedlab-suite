import pyxel

from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.sluicewell.canal import rain, storm
from retrospeedlab.games.sluicewell.cast import PROP, blit
from retrospeedlab.games.sluicewell.locks import LOCKS
from retrospeedlab.games.sluicewell.narrowboat import bob
from retrospeedlab.games.sluicewell.palette import (
    BRICK,
    DEEP,
    FERN,
    FOAM,
    MOSS,
    SAND,
    SLATE,
    SPRAY,
    STEEL,
    TIMBER,
)
from retrospeedlab.games.sluicewell.sheet import FONT

LEFT, PITCH, TOP, DROP, FLOOR = 6, 34, 84, 18, 196
HOME_WIDTH, HOME_HEIGHT = 30, 22
LOW, HIGH, RISE = 8, 15, 150
JAMMED = "FLOOD GATE"
BLINK = 16


def ground(step: int) -> int:
    return TOP + step * DROP


def lock_gate(x: int, step: int, jammed: bool, clock: int) -> None:
    shake = (clock // 2 % 2 * 2 - 1) if jammed else 0
    top = ground(step) - HIGH - 6
    pyxel.rect(x - 2 + shake, top, 5, HIGH + 8, BRICK if jammed else TIMBER)
    pyxel.rect(x - 4 + shake, top - 2, 9, 3, SLATE)
    if jammed:
        for link in range(3):
            pyxel.circb(x + shake, top + 5 + link * 5, 2, STEEL)


def home(left: int, y: int, clock: int) -> None:
    pyxel.rect(left, y, pyxel.width - left, FLOOR - y, FERN)
    pyxel.line(left, y, pyxel.width, y, MOSS)
    x = left + 8
    pyxel.rect(x, y - HOME_HEIGHT, HOME_WIDTH, HOME_HEIGHT, BRICK)
    pyxel.tri(
        x - 2, y - HOME_HEIGHT, x + HOME_WIDTH + 1, y - HOME_HEIGHT, x + HOME_WIDTH // 2, y - HOME_HEIGHT - 8, SLATE
    )
    for window in range(3):
        lit = SAND if (clock // 20 + window) % 7 else STEEL
        pyxel.rect(x + 3 + window * 9, y - HOME_HEIGHT + 6, 6, 6, lit)


def staircase(clock: int) -> None:
    storm(clock, FLOOR, -1)
    level = LOW + (HIGH - LOW) * min(clock, RISE) // RISE
    for step in range(len(LOCKS)):
        x, y = LEFT + step * PITCH, ground(step)
        pyxel.rect(x, y, PITCH, FLOOR - y, FERN)
        pyxel.line(x, y, x + PITCH - 1, y, MOSS)
        pyxel.rect(x, y - level, PITCH, level, DEEP)
        pyxel.line(x, y - level, x + PITCH - 1, y - level, SPRAY)
        write(FONT, x + PITCH // 2 - 2, y + 6, str(step + 1), FOAM, 1)
        lock_gate(x, step, False, clock)
        if (clock + step * 9) % 24 < 12:
            pyxel.pset(x + 3, y - level - 2 - (clock + step * 9) % 12 // 3, SPRAY)
    last = LEFT + len(LOCKS) * PITCH
    home(last, ground(len(LOCKS) - 1), clock)
    lock_gate(last, len(LOCKS) - 1, True, clock)
    if clock // BLINK % 2:
        write(FONT, last - text_width(JAMMED, 1) + 2, ground(len(LOCKS) - 1) - HIGH - 18, JAMMED, SAND, 1)
    blit("Barge", LEFT + PITCH // 2, ground(0) - level + 4 + bob(clock), False, PROP)
    blit("Dot", LEFT + PITCH // 2 - 8, ground(0) - level - 2 + bob(clock), False, PROP)
    rain(clock, 40, pyxel.height)
