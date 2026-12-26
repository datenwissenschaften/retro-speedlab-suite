import pyxel

from retrospeedlab.games.tiltknight.draw import thick
from retrospeedlab.games.tiltknight.palette import BRASS, GOLD, INK, MIST, RED, STONE, WHITE

ANGRY, DIZZY, ASLEEP = range(3)
CRACK = ((0, -10), (-2, -6), (2, -3), (-1, 1), (3, 4), (0, 7), (2, 10))
RING_SPAN = 30
RINGS = 3


def angry_eyes(x: int, y: int, s: int) -> None:
    for side in (-1, 1):
        pyxel.tri(x + side * 7 * s, y - 5 * s, x + side * 2 * s, y - 2 * s, x + side * 6 * s, y - s, INK)
    pyxel.rect(x - 5 * s, y + 3 * s, 11 * s, 2 * s, INK)
    for tooth in range(-4, 5, 3):
        pyxel.rect(x + tooth * s, y + 3 * s, s, s, WHITE)


def dizzy_eyes(x: int, y: int, s: int) -> None:
    for side in (-1, 1):
        cx = x + side * 4 * s
        thick((cx - 2 * s, y - 4 * s), (cx + 2 * s, y), INK)
        thick((cx - 2 * s, y), (cx + 2 * s, y - 4 * s), INK)
    for step in range(-4, 4):
        pyxel.pset(x + step * s, y + 4 * s + (step % 2) * s, INK)


def sleepy_eyes(x: int, y: int, s: int) -> None:
    for side in (-1, 1):
        pyxel.line(x + side * 6 * s, y - 2 * s, x + side * 2 * s, y - 2 * s, INK)
    pyxel.circ(x, y + 4 * s, s, INK)


FACES = (angry_eyes, dizzy_eyes, sleepy_eyes)


def draw_tyrant(x: int, y: int, s: int, face: int, crack: int) -> None:
    body, rim = (MIST, STONE) if face == ASLEEP else (GOLD, BRASS)
    pyxel.circ(x, y - 3 * s, 9 * s, body)
    pyxel.tri(x - 12 * s, y + 10 * s, x + 12 * s, y + 10 * s, x, y - 8 * s, body)
    pyxel.rect(x - 12 * s, y + 8 * s, 24 * s + 1, 3 * s, rim)
    pyxel.circ(x - 5 * s, y - 7 * s, s + 1, WHITE)
    for offset in (-6, 0, 6):
        tip = x + offset * s
        pyxel.tri(tip - 2 * s, y - 11 * s, tip + 2 * s, y - 11 * s, tip, y - 16 * s, RED)
    FACES[face](x, y, s)
    for (ax, ay), (bx, by) in list(zip(CRACK, CRACK[1:]))[:crack]:
        thick((x + 5 * s + ax * s, y + ay * s), (x + 5 * s + bx * s, y + by * s), INK)
    pyxel.circ(x, y + 12 * s, 2 * s, rim)


def rings(x: int, y: int, since: int) -> None:
    if not 0 <= since < RING_SPAN:
        return
    pyxel.dither(1 - since / RING_SPAN)
    for ring in range(RINGS):
        pyxel.circb(x, y, 20 + since * 2 + ring * 8, WHITE)
    pyxel.dither(1.0)
