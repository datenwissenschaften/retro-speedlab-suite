import pyxel

from retrospeedlab.games.cinderhook.backdrop import draw_town
from retrospeedlab.games.cinderhook.cast import HERO, WALK, act, blit, flick, flick_move, kid, sky, walker
from retrospeedlab.games.cinderhook.palette import BARK, DUSK, FOG, GOLD, PLUM, SLATE, WOOD
from retrospeedlab.games.cinderhook.sparkle import notes
from retrospeedlab.games.cinderhook.themes import THEMES
from retrospeedlab.games.shared.cutscene import Move

STREET_Y = 192
STEP_Y = 168
HOUSE_X = 172
ARLO = (204, STEP_Y)
KID_WALK = ("Arlo run", "Arlo glad")
KIDS_PASS = (16, 176)
WAVE = (62, 104)
FLICK_STOP = (150, STREET_Y)
RAISES, GLAD, HOPS, CHEERS = 66, 92, 118, 140
ROCKET_HAND = (12, -16)
FLICK_IN = walker(WALK, (-12, STREET_Y), FLICK_STOP, (0, RAISES))
ARLO_HOP = Move(("Arlo glad",), 6, ARLO, ARLO, HOPS, CHEERS, 12, True, HERO)


def street(clock: int) -> None:
    sky(0, clock)
    draw_town(THEMES[0], clock // 3, clock)
    pyxel.rect(0, STEP_Y + 8, pyxel.width, pyxel.height - STEP_Y, SLATE)
    for x in range(0, pyxel.width, 12):
        pyxel.line(x, STREET_Y + 2, x + 6, STREET_Y + 2, DUSK)
        pyxel.line(x + 6, STEP_Y + 14, x + 12, STEP_Y + 14, DUSK)
    pyxel.rect(HOUSE_X, 64, pyxel.width - HOUSE_X, STEP_Y + 8 - 64, PLUM)
    pyxel.tri(HOUSE_X - 6, 64, pyxel.width + 6, 64, HOUSE_X + 50, 36, PLUM)
    pyxel.rect(HOUSE_X + 50, 86, 16, 14, DUSK)
    pyxel.rect(ARLO[0] - 10, 118, 24, STEP_Y - 118, BARK)
    pyxel.rect(HOUSE_X + 4, STEP_Y, pyxel.width - HOUSE_X - 8, 8, FOG)
    pyxel.rect(ARLO[0] + 18, STEP_Y - 11, 16, 11, WOOD)
    pyxel.rect(ARLO[0] + 22, STEP_Y - 14, 8, 3, BARK)
    pyxel.pset(ARLO[0] + 25, STEP_Y - 7, GOLD)


def lonely(clock: int) -> None:
    street(clock)
    blit("Arlo cheer" if WAVE[0] <= clock < WAVE[1] else "Arlo", ARLO[0], ARLO[1], True, HERO)
    for look in range(3):
        move = walker(KID_WALK, (-20 - look * 22, STREET_Y), (300 - look * 22, STREET_Y), KIDS_PASS)
        if move.shown(clock):
            kid(move.name(clock + look * 3), move.place(clock), False, look)


def promise(clock: int) -> None:
    street(clock)
    if clock < GLAD:
        blit("Arlo", ARLO[0], ARLO[1], True, HERO)
    elif clock < HOPS:
        blit("Arlo glad", ARLO[0], ARLO[1], True, HERO)
    act(ARLO_HOP, clock)
    if clock >= CHEERS:
        blit("Arlo cheer", ARLO[0], ARLO[1], True, HERO)
    flick_move(FLICK_IN, clock, 3)
    if clock < RAISES:
        return
    flick("Flick raise", FLICK_STOP, False, HERO, clock, 3)
    rocket = (FLICK_STOP[0] + ROCKET_HAND[0], FLICK_STOP[1] + ROCKET_HAND[1] - 2 * (clock // 10 % 2))
    blit("Rocket", rocket[0], rocket[1], False, HERO)
    notes(rocket[0] + 6, rocket[1] - 30, clock - RAISES, 14)
