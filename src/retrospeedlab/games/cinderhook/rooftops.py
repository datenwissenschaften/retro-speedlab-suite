import pyxel

from retrospeedlab.games.cinderhook.actors import fuse
from retrospeedlab.games.cinderhook.backdrop import draw_town
from retrospeedlab.games.cinderhook.cast import HERO, flick, sky
from retrospeedlab.games.cinderhook.draw import recolor, sprite, tile
from retrospeedlab.games.cinderhook.palette import SLATE
from retrospeedlab.games.cinderhook.themes import THEMES
from retrospeedlab.games.cinderhook.tuning import TILE

RINGS = ((80, 40), (196, 40))
SWINGS = ((0, 60, -45, 45), (76, 136, -45, 30))
LONG_ROPE, BURNT = 90, 16
HAND = 20
LANDING = (236, 160)
LANDS = 160


def roof(left: int, right: int, top: int) -> None:
    recolor(THEMES[0].roof)
    for x in range(left, right, TILE):
        tile("Roof cap", x, top)
        for row in range(1, 6):
            tile("Wall A" if (x // TILE + row) % 2 else "Wall B", x, top + row * TILE)
    pyxel.pal()


def hand_at(clock: int) -> tuple[tuple[int, int], int] | None:
    for index, (begin, end, start, finish) in enumerate(SWINGS):
        if begin <= clock < end:
            done = (clock - begin) / (end - begin)
            angle = start + (finish - start) * (1 - pyxel.cos(180 * done)) / 2
            length = LONG_ROPE - round(BURNT * done)
            x, y = RINGS[index]
            return (x + round(pyxel.sin(angle) * length), y + round(pyxel.cos(angle) * length)), index
    return None


def flight(clock: int) -> tuple[int, int]:
    first_end, second_end = (132, 92 + HAND), (233, 104 + HAND)
    if clock < SWINGS[1][0]:
        return first_end[0], first_end[1] + (clock - SWINGS[0][1]) * 3 // 4
    done = min(LANDS, clock) - SWINGS[1][1]
    span = LANDS - SWINGS[1][1]
    hop = 4 * 20 * done * (span - done) // (span * span)
    return second_end[0] + 3 * done // span, second_end[1] + (LANDING[1] - second_end[1]) * done // span - hop


def swing(clock: int) -> None:
    sky(0, clock)
    draw_town(THEMES[0], clock, clock)
    roof(0, 48, 168)
    roof(208, pyxel.width, LANDING[1])
    for x, y in RINGS:
        pyxel.line(x, 0, x, y - 4, SLATE)
        sprite("Ring", x - 4, y - 4, False)
    held = hand_at(clock)
    if held:
        hand, index = held
        fuse(hand, RINGS[index], clock)
        flick("Flick swing", (hand[0], hand[1] + HAND), False, HERO, clock, 3)
        return
    name = "Flick stand" if clock >= LANDS else "Flick air"
    flick(name, LANDING if clock >= LANDS else flight(clock), False, HERO, clock, 3)
