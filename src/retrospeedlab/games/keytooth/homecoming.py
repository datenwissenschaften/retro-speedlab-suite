import pyxel

from retrospeedlab.games.keytooth.backstep import (
    CRACK,
    DOOR_BOTTOM,
    DOOR_X,
    KEYHOLE,
    KITTENS,
    SHUT,
    SMUDGE_SPOT,
    WIDE,
    draw_back_step,
    snowfall,
    tinted_kitten,
)
from retrospeedlab.games.keytooth.cast import CLOSE, FULL_SET, HERO, blit, key
from retrospeedlab.games.keytooth.flourish import hearts, notes
from retrospeedlab.games.keytooth.keyring import jingle, key_ring
from retrospeedlab.games.keytooth.palette import BONE, GOLD, INK, ROSE
from retrospeedlab.games.keytooth.sheet import FONT
from retrospeedlab.games.keytooth.tuning import START_TEETH
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write_shadowed

DRIFT, DRIFT_MORE = 6, 24
CAP_GROWS = 40
EARS_UP, CLICK = 56, 160
THRESHOLD = (DOOR_X + 32, DOOR_BOTTOM + 1)
KITTEN_LANDINGS = ((84, 172), (100, 177), (68, 176))
PURRS = 90
HOPS = tuple(
    Move(("Kitten hop",), 4, THRESHOLD, landing, 8 + index * 16, 40 + index * 16, 30, True, HERO)
    for index, landing in enumerate(KITTEN_LANDINGS)
)


def drift(clock: int) -> int:
    return DRIFT + min(DRIFT, clock // DRIFT_MORE)


def snow_cap(x: int, y: int, clock: int) -> None:
    pyxel.dither(min(1.0, clock / (CAP_GROWS * 4)))
    pyxel.elli(x - 18, y - 22, 34, 6, BONE)
    pyxel.dither(1.0)


def curled(clock: int) -> None:
    draw_back_step(clock, False, False, SHUT, drift(clock))
    breathing = 1 if clock // 40 % 2 else 0
    blit("Smudge curl", SMUDGE_SPOT[0], SMUDGE_SPOT[1] + breathing, True, CLOSE)
    snow_cap(SMUDGE_SPOT[0], SMUDGE_SPOT[1] + breathing, clock)
    snowfall(clock // 2)


def jingling(clock: int) -> None:
    draw_back_step(clock, False, False, CRACK if clock >= CLICK else SHUT, drift(clock + 190))
    if clock < EARS_UP:
        blit("Smudge curl", *SMUDGE_SPOT, True, CLOSE)
    else:
        blit("Smudge flick" if clock // 30 % 2 else "Smudge", *SMUDGE_SPOT, False, CLOSE)
    if clock < CLICK:
        notes(KEYHOLE[0] + 4, KEYHOLE[1] - 4, clock - 12, 18, GOLD)
        jingle(*KEYHOLE, clock, BONE)
    elif clock < CLICK + 30:
        write_shadowed(FONT, KEYHOLE[0] + 10, KEYHOLE[1] - 30 - (clock - CLICK) // 4, "CLICK!", (GOLD, INK), 1)
    snowfall(clock // 2)


def reunion(clock: int) -> None:
    draw_back_step(clock, True, False, WIDE, DRIFT)
    rub = round(pyxel.sin((clock - PURRS) * 4) * 3) if clock >= PURRS else 0
    blit("Smudge purr" if clock >= PURRS else "Smudge", SMUDGE_SPOT[0] + rub, SMUDGE_SPOT[1], False, CLOSE)
    wiggle = 2 if PURRS + 30 <= clock < PURRS + 40 else 0
    key("Tine down", (THRESHOLD[0], THRESHOLD[1] - wiggle), HERO, START_TEETH, False)
    key_ring(THRESHOLD[0] + 16, THRESHOLD[1] - 30, 1, clock, FULL_SET)
    for index, hop in enumerate(HOPS):
        coat = KITTENS[index][1]
        if hop.shown(clock):
            tinted_kitten("Kitten hop", *hop.place(clock), coat)
        elif clock >= hop.finish:
            landing = KITTEN_LANDINGS[index]
            bounce = 1 if (clock // 8 + index) % 3 == 0 else 0
            tinted_kitten("Kitten", landing[0], landing[1] - bounce, coat)
    hearts(SMUDGE_SPOT[0] + 20, SMUDGE_SPOT[1] - 40, clock - PURRS, ROSE)
    snowfall(clock // 3)
