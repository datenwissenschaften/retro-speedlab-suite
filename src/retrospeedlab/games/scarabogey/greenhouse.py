import pyxel

from retrospeedlab.games.scarabogey.palette import BARK, CREAM, LEAF, LIME, NIGHT, SAND, SKY, SOIL

BENCH_Y, ROOM_FLOOR = 118, 176
PANE = 48
SEEDLINGS = (20, 60, 100, 220)
STARS = 16


def glasshouse(sky: tuple[int, ...], clock: int) -> None:
    sky_glass(sky, clock)
    benches(clock)


def sky_glass(sky: tuple[int, ...], clock: int) -> None:
    band = BENCH_Y // len(sky) + 1
    for index, color in enumerate(sky):
        pyxel.rect(0, index * band, pyxel.width, band, color)
    if sky[0] == NIGHT:
        for star in range(STARS):
            roll = star * 97 * 31
            pyxel.pset(roll % pyxel.width, roll // 7 % 60, CREAM if (clock // 12 + star) % 7 else SAND)


def benches(clock: int) -> None:
    for x in range(-2, pyxel.width, PANE):
        pyxel.rect(x, 0, 3, BENCH_Y, SOIL)
    pyxel.rect(0, 58, pyxel.width, 2, SOIL)
    pyxel.line(0, 0, pyxel.width, 0, SOIL)
    for x in SEEDLINGS:
        flowerpot(x, BENCH_Y - 6, 5, 6)
        sway = clock // 24 % 2
        pyxel.line(x, BENCH_Y - 8, x - 2 + sway, BENCH_Y - 15, LEAF)
        pyxel.pset(x - 3 + sway, BENCH_Y - 15, LIME)
        pyxel.pset(x - 1 + sway, BENCH_Y - 16, LIME)
    pyxel.rect(0, BENCH_Y, pyxel.width, 5, BARK)
    pyxel.line(0, BENCH_Y, pyxel.width, BENCH_Y, SAND)
    pyxel.rect(0, BENCH_Y + 5, pyxel.width, ROOM_FLOOR - BENCH_Y - 5, SOIL)
    for x in range(12, pyxel.width, 40):
        pyxel.rect(x, BENCH_Y + 5, 4, ROOM_FLOOR - BENCH_Y - 5, BARK)
    pyxel.rect(0, ROOM_FLOOR, pyxel.width, pyxel.height - ROOM_FLOOR, BARK)
    pyxel.line(0, ROOM_FLOOR, pyxel.width, ROOM_FLOOR, SAND)
    for row, y in enumerate(range(ROOM_FLOOR + 8, pyxel.height, 8)):
        pyxel.line(0, y, pyxel.width, y, SOIL)
        for x in range(row % 2 * 12, pyxel.width, 24):
            pyxel.line(x, y - 7, x, y - 1, SOIL)


def flowerpot(x: int, rim: int, half: int, depth: int) -> None:
    foot, lip = half * 2 // 3, max(2, half // 4)
    pyxel.tri(x - half, rim, x + half, rim, x + foot, rim + depth, BARK)
    pyxel.tri(x - half, rim, x - foot, rim + depth, x + foot, rim + depth, BARK)
    pyxel.line(x - half // 2, rim + depth // 4, x - foot // 2, rim + depth - 2, SAND)
    pyxel.rect(x - half - lip, rim - lip * 2, (half + lip) * 2, lip * 2 + 1, BARK)
    pyxel.line(x - half - lip, rim - lip * 2, x + half + lip - 1, rim - lip * 2, SAND)
    pyxel.line(x - half - lip, rim, x + half + lip - 1, rim, SOIL)


def moonbeam(clock: int) -> None:
    pyxel.dither(0.15 + 0.05 * (clock // 30 % 2))
    pyxel.tri(20, 0, 70, 0, 160, ROOM_FLOOR, SKY)
    pyxel.dither(1.0)
