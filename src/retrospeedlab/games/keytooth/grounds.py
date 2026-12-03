import pyxel

from retrospeedlab.games.keytooth.palette import (
    BONE,
    BRASS,
    CYAN,
    DUSK,
    GOLD,
    INK,
    MOSS,
    NIGHT,
    ORANGE,
    PLUM,
    RED,
    ROSE,
    RUST,
    STONE,
    TEAL,
)
from retrospeedlab.games.keytooth.tuning import COLUMNS, ROWS, TILE

WIDTH, HEIGHT = COLUMNS * TILE, ROWS * TILE
EMBLEM_SHADE = 0.5
CHECKER_SHADE = 0.3
CARPET_SHADE = 0.6
FLICKER = 6
SPOKES = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))


def flagstones(left: int, top: int, room: int) -> None:
    pyxel.rect(left, top, WIDTH, HEIGHT, NIGHT)
    for course, y in enumerate(range(top, top + HEIGHT, 20)):
        x = left - (course * 13 + room * 7) % 24
        while x < left + WIDTH:
            width = 22 + (x * 3 + course * 5) % 17
            pyxel.rectb(x, y, width, 20, DUSK)
            if (x + course) % 5 == 0:
                pyxel.line(x + 4, y + 5, x + 9, y + 11, DUSK)
            x += width


def plates(left: int, top: int, room: int) -> None:
    pyxel.rect(left, top, WIDTH, HEIGHT, NIGHT)
    for y in range(top, top + HEIGHT, 32):
        for x in range(left, left + WIDTH, 32):
            pyxel.rectb(x, y, 32, 32, DUSK)
            for cx, cy in ((3, 3), (28, 3), (3, 28), (28, 28)):
                pyxel.pset(x + cx, y + cy, RUST)


def checker(left: int, top: int, room: int) -> None:
    pyxel.rect(left, top, WIDTH, HEIGHT, NIGHT)
    pyxel.dither(CHECKER_SHADE)
    for row in range(ROWS):
        for column in range(row % 2, COLUMNS, 2):
            pyxel.rect(left + column * TILE, top + row * TILE, TILE, TILE, PLUM)
    pyxel.dither(1.0)


def sand(left: int, top: int, room: int) -> None:
    pyxel.rect(left, top, WIDTH, HEIGHT, INK)
    for grain in range(160):
        gx = (grain * 37 + room * 11) % WIDTH
        gy = (grain * 53 + room * 5) % HEIGHT
        pyxel.pset(left + gx, top + gy, DUSK if grain % 3 else STONE)


def planks(left: int, top: int, room: int) -> None:
    pyxel.rect(left, top, WIDTH, HEIGHT, NIGHT)
    for course, y in enumerate(range(top, top + HEIGHT, 8)):
        pyxel.line(left, y, left + WIDTH - 1, y, DUSK)
        for x in range(left + course * 19 % 48, left + WIDTH, 48):
            pyxel.line(x, y, x, y + 7, DUSK)


def carpet(left: int, top: int, room: int) -> None:
    flagstones(left, top, room)
    runner = left + WIDTH // 2 - 3 * TILE // 2
    pyxel.dither(CARPET_SHADE)
    pyxel.rect(runner, top, 3 * TILE, HEIGHT, RED)
    pyxel.dither(1.0)
    pyxel.line(runner + 2, top, runner + 2, top + HEIGHT, GOLD)
    pyxel.line(runner + 3 * TILE - 3, top, runner + 3 * TILE - 3, top + HEIGHT, GOLD)
    for y in range(top + 8, top + HEIGHT, 16):
        pyxel.pset(left + WIDTH // 2, y, BRASS)


def compass(x: int, y: int, frame: int) -> None:
    pyxel.circb(x, y, 26, STONE)
    for dx, dy in SPOKES:
        reach = 30 if dx == 0 or dy == 0 else 16
        pyxel.line(x, y, x + dx * reach, y + dy * reach, STONE)
    pyxel.tri(x - 4, y, x + 4, y, x, y - 30, BONE)


def gear(x: int, y: int, frame: int) -> None:
    for dx, dy in SPOKES:
        pyxel.rect(x + dx * 24 - 3, y + dy * 24 - 3, 7, 7, RUST)
    pyxel.circ(x, y, 22, RUST)
    pyxel.circ(x, y, 8, NIGHT)
    pyxel.circb(x, y, 15, ORANGE)


def candle_ring(x: int, y: int, frame: int) -> None:
    pyxel.circb(x, y, 26, ROSE)
    for index, (dx, dy) in enumerate(SPOKES):
        cx, cy = x + dx * 24 * (3 if dx and dy else 4) // 4, y + dy * 24 * (3 if dx and dy else 4) // 4
        pyxel.rect(cx - 1, cy - 3, 3, 5, BONE)
        pyxel.pset(cx, cy - 4 - (frame // FLICKER + index) % 2, GOLD)


def bell_mold(x: int, y: int, frame: int) -> None:
    for radius, color in ((28, TEAL), (20, CYAN), (12, TEAL)):
        pyxel.circb(x, y, radius, color)
    pyxel.tri(x - 8, y + 6, x + 8, y + 6, x, y - 10, CYAN)


def vault_dial(x: int, y: int, frame: int) -> None:
    pyxel.circ(x, y, 26, MOSS)
    pyxel.circ(x, y, 20, NIGHT)
    turn = frame // FLICKER % len(SPOKES)
    for index, (dx, dy) in enumerate(SPOKES):
        pyxel.line(x, y, x + dx * 16, y + dy * 16, GOLD if index == turn else MOSS)
    pyxel.circ(x, y, 4, GOLD)


def crown(x: int, y: int, frame: int) -> None:
    pyxel.rect(x - 14, y + 2, 29, 9, GOLD)
    for point in (-14, -2, 10):
        pyxel.tri(x + point, y + 2, x + point + 4, y + 2, x + point + 2, y - 10, GOLD)
    for gem in (-8, 0, 8):
        pyxel.pset(x + gem, y + 6, RED)


FLOORS = (flagstones, plates, checker, sand, planks, carpet)
EMBLEMS = (compass, gear, candle_ring, bell_mold, vault_dial, crown)


def draw_floor(look: int, room: int, left: int, top: int, frame: int) -> None:
    FLOORS[look](left, top, room)
    pyxel.dither(EMBLEM_SHADE)
    EMBLEMS[look](left + WIDTH // 2, top + HEIGHT // 2, frame)
    pyxel.dither(1.0)


def torch(x: int, y: int, accent: int, frame: int) -> None:
    pyxel.rect(x - 1, y, 3, 5, INK)
    pyxel.rect(x - 2, y - 1, 5, 2, BRASS)
    flame = frame // FLICKER % 2
    pyxel.tri(x - 2, y - 1, x + 2, y - 1, x + flame - 1, y - 6, ORANGE)
    pyxel.pset(x, y - 3, accent)
