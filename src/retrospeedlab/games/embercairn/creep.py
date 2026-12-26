import pyxel

from retrospeedlab.games.embercairn.arena import draw_flame, draw_ground, draw_ring_path
from retrospeedlab.games.embercairn.draw import faded, glow, solid, sprite
from retrospeedlab.games.embercairn.palette import BONE, EMBER, FLAME, INK
from retrospeedlab.games.embercairn.ring import UNIT, cosine, sine

CENTER = (128, 104)
RING = 30
FLAMES = 3
SPIN = 3
TRIP, BURN = 96, 14
CORNERS = (
    ((-12, -12), ("Smudge", "Smudge squish")),
    ((268, -8), ("Lurcher", "Lurcher leap")),
    ((-12, 212), ("Drowse", "Drowse step")),
    ((268, 216), ("Smudge", "Smudge squish")),
)
SPARK_RAYS = 8


def dark(clock: int, hold: int) -> None:
    faded(0.55)
    for x, y in ((0, 0), (pyxel.width, 0), (0, 200), (pyxel.width, 200)):
        pyxel.circ(x, y, 40 + min(clock, hold) // 2, INK)
    solid()


def ring(clock: int) -> None:
    x, y = CENTER
    glow(x, y, RING + 12, FLAME, 0.1)
    draw_ring_path(x, y, RING, 0, EMBER)
    sprite("Cairn", x - 8, y - 12, False)
    for flame in range(FLAMES):
        turn = clock * SPIN + flame * 256 // FLAMES
        draw_flame(x + cosine(turn) * RING // UNIT, y + sine(turn) * RING // UNIT, clock)


def burst(x: int, y: int, age: int) -> None:
    for ray in range(SPARK_RAYS):
        turn = ray * 256 // SPARK_RAYS
        reach = 4 + age
        pyxel.pset(x + cosine(turn) * reach // UNIT, y + sine(turn) * reach // UNIT, FLAME if ray % 2 else BONE)
    if age > BURN // 2:
        sprite("Ember", x - 4, y - 4 - age // 3, False)


def foe(corner: int, clock: int) -> None:
    (start_x, start_y), names = CORNERS[corner]
    trip = (clock + corner * TRIP // len(CORNERS)) % (TRIP + BURN)
    x, y = CENTER
    if trip >= TRIP:
        angle = (start_x - x, start_y - y)
        length = max(abs(angle[0]), abs(angle[1]))
        burst(x + angle[0] * RING // length, y + angle[1] * RING // length, trip - TRIP)
        return
    reach = 1 - RING / max(abs(start_x - x), abs(start_y - y))
    fx = start_x + round((x - start_x) * reach * trip / TRIP)
    fy = start_y + round((y - start_y) * reach * trip / TRIP)
    sprite(names[clock // 8 % 2], fx - 8, fy - 8, start_x > x)


def draw_creep(theme: int, clock: int) -> None:
    pyxel.cls(INK)
    draw_ground(theme, 0)
    dark(clock, 120)
    ring(clock)
    for corner in range(len(CORNERS)):
        foe(corner, clock)
