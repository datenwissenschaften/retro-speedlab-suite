import pyxel

from retrospeedlab.games.drumfort.orchard import GROUND_Y, grass
from retrospeedlab.games.drumfort.palette import (
    BRASS,
    BRONZE,
    CREAM,
    GOLD,
    INK,
    MAROON,
    MOSS,
    NIGHT,
    ORANGE,
    PLUM,
    RUST,
)
from retrospeedlab.games.drumfort.screens import draw_night
from retrospeedlab.games.drumfort.sprites import tinted
from retrospeedlab.games.drumfort.stagehand import CLOSE, HERO, blit, cast
from retrospeedlab.games.shared.cutscene import Move

EYES_ONLY, STOMP_EVERY = 70, 40
EYES = (-50, -38)
CREW = tuple(
    Move(("Nibbler 1", "Nibbler 2"), 6, (200 + gap, GROUND_Y), (70 + gap, GROUND_Y), 0, 200, 0, False, HERO)
    for gap in (0, 30, 60)
)
ROWS = (("Winder 1", "Bulwark 1"), ("Winder 1", "Winder 1"), ("Corker 1", "Corker 1", "Sparker 1"))
DRUM_LEFT, DRUM_TOP, STAVE = 52, 52, 44
TURNS, TURNED = 60, 84
VOLLEY, POPS = 96, 150


def drum_shift(clock: int) -> int:
    return max(0, min(STAVE, (clock - TURNS) * STAVE // (TURNED - TURNS)))


def staves(clock: int) -> None:
    pyxel.clip(DRUM_LEFT, DRUM_TOP, pyxel.width - DRUM_LEFT, 3 * STAVE)
    for lane in range(4):
        top = DRUM_TOP + lane * STAVE - drum_shift(clock)
        pyxel.rect(DRUM_LEFT, top, pyxel.width, STAVE, (MOSS, BRONZE)[lane % 2])
        pyxel.line(DRUM_LEFT, top + STAVE - 2, pyxel.width, top + STAVE - 2, BRASS)
        for column, name in enumerate(ROWS[lane % len(ROWS)]):
            blit(name, DRUM_LEFT + 22 + column * 34, top + STAVE - 4, False, HERO)
    pyxel.clip()
    for band, shade in ((0, 0.6), (STAVE * 3 - 8, 0.6)):
        pyxel.dither(shade)
        pyxel.rect(DRUM_LEFT, DRUM_TOP + band, pyxel.width, 8, INK)
        pyxel.dither(1.0)
    pyxel.rect(DRUM_LEFT - 6, DRUM_TOP - 4, 6, 3 * STAVE + 8, BRASS)


def target(clock: int) -> None:
    foot = DRUM_TOP + 2 * STAVE - 4
    x = max(176, 250 - clock // 2)
    if clock < POPS:
        blit(f"Nibbler {clock // 6 % 2 + 1}", x, foot, False, HERO)
        for cork in range(VOLLEY, min(clock, POPS), 12):
            cx = DRUM_LEFT + 40 + (clock - cork) * 4
            if cx < x - 8:
                pyxel.circ(cx, foot - 22, 2, ORANGE)
    elif clock < POPS + 18:
        blit(f"Boom {(clock - POPS) // 6 + 1}", x, foot - 12, False, HERO)


def drum(clock: int) -> None:
    draw_night(clock)
    staves(clock)
    target(clock)
    turning = TURNS <= clock < TURNED
    blit(f"Gear {clock // 4 % 2 + 1 if turning else 1}", 24, DRUM_TOP + 3 * STAVE // 2 + 8, False, HERO)
    blit(f"Pim {clock // 4 % 2 + 1 if turning else 1}", 24, 186, False, HERO)


def ferrox(clock: int) -> None:
    stomp = clock >= EYES_ONLY and clock % STOMP_EVERY < 4
    pyxel.camera(0, clock % 2 * 2 - 1 if stomp else 0)
    pyxel.cls(NIGHT)
    for band, shade in ((80, 0.2), (40, 0.4)):
        pyxel.dither(shade)
        pyxel.rect(0, GROUND_Y - band, pyxel.width, band, MAROON)
    pyxel.dither(1.0)
    grass(GROUND_Y, PLUM, NIGHT)
    x = 340 - min(clock, 170) * 5 // 6
    tinted(INK if clock < EYES_ONLY else PLUM)
    pyxel.pal(GOLD, RUST)
    pyxel.pal(ORANGE, RUST)
    pyxel.pal(CREAM, ORANGE)
    blit(f"Ferrox {clock // 20 % 2 + 1}", x, GROUND_Y, False, CLOSE)
    pyxel.pal()
    for eye in EYES:
        pyxel.dither(0.35 + clock // 4 % 2 * 0.15)
        pyxel.circ(x + eye, GROUND_Y - 43, 5, RUST)
        pyxel.dither(1.0)
        pyxel.rect(x + eye - 1, GROUND_Y - 44, 4, 3, ORANGE)
    cast(CREW, clock)
    blit("Pim 2", 30, GROUND_Y, False, HERO)
    pyxel.camera()
