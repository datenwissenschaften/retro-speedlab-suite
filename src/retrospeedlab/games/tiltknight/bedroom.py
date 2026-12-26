import pyxel

from retrospeedlab.games.tiltknight.cast import bust
from retrospeedlab.games.tiltknight.draw import label
from retrospeedlab.games.tiltknight.palette import BROWN, GOLD, INK, MIST, NIGHT, RED, SLATE, STONE, TAN, WHITE
from retrospeedlab.games.tiltknight.scenery import dawn_sky, mullions, night_sky
from retrospeedlab.games.tiltknight.tyrant import ASLEEP, draw_tyrant

WINDOW = (176, 60, 56, 52)
PILLOW_X, PILLOW_Y, FACE = 68, 134, 4
BLINK_EVERY, BLINK_FRAMES = 70, 5
TICK = 30
PATCHES = (RED, GOLD, MIST, RED, GOLD)
DAWN_FROM, DAWN_STEP = 30, 14
Z_EVERY, Z_RISE = 24, 48


def window(clock: int, dawn: int) -> None:
    x, y, width, height = WINDOW
    pyxel.rect(x - 4, y - 4, width + 8, height + 8, BROWN)
    pyxel.clip(x, y, width, height)
    if dawn:
        dawn_sky(y, height, dawn)
    else:
        night_sky(y - 20, height + 20, clock)
    pyxel.rect(x + 30, y + 22, 20, height, STONE)
    pyxel.tri(x + 28, y + 22, x + 52, y + 22, x + 40, y + 6, RED)
    draw_tyrant(x + 40, y + 34, 1, ASLEEP, 6)
    pyxel.clip()
    mullions(*WINDOW)


def nightstand(clock: int) -> None:
    pyxel.rect(146, 140, 22, 36, BROWN)
    pyxel.circ(157, 130, 8, GOLD)
    pyxel.circ(157, 130, 6, WHITE)
    hand = clock // TICK * 30
    pyxel.line(157, 130, 157 + pyxel.cos(hand - 90) * 5, 130 + pyxel.sin(hand - 90) * 5, INK)
    pyxel.line(157, 130, 157, 126, INK)


def bed(face: str) -> None:
    pyxel.rect(24, 84, 8, 92, BROWN)
    pyxel.rect(24, 80, 112, 6, BROWN)
    pyxel.circ(28, 80, 4, TAN)
    pyxel.elli(28, 102, 80, 32, WHITE)
    bust(face, PILLOW_X, PILLOW_Y, 9, FACE)
    for patch, color in enumerate(PATCHES):
        pyxel.rect(32 + patch * 22, 132, 22, 36, color)
        pyxel.rectb(32 + patch * 22, 132, 22, 36, BROWN)
    pyxel.rect(30, 166, 112, 10, TAN)


def room(clock: int, dawn: int, face: str) -> None:
    pyxel.cls(SLATE)
    for x in range(0, pyxel.width, 16):
        pyxel.line(x, 40, x, 176, NIGHT)
    window(clock, dawn)
    pyxel.rect(0, 176, pyxel.width, pyxel.height - 176, BROWN)
    for y in range(180, pyxel.height, 8):
        pyxel.line(0, y, pyxel.width, y, INK)
    nightstand(clock)
    bed(face)


def awake(clock: int) -> None:
    blinking = clock % BLINK_EVERY < BLINK_FRAMES
    room(clock, 0, "Mrs Puddick dozes" if blinking else "Mrs Puddick wide awake")


def asleep(clock: int) -> None:
    room(clock, max(0, min(4, (clock - DAWN_FROM) // DAWN_STEP)), "Mrs Puddick dozes")
    for z in range(clock // Z_EVERY + 1):
        rise = clock - z * Z_EVERY
        if rise < Z_RISE:
            label(PILLOW_X + 26 + rise // 4, PILLOW_Y - 40 - rise, "Z", WHITE if z % 2 else MIST, 1 + z % 2)
