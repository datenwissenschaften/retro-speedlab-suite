import pyxel

from retrospeedlab.games.hushbeat.cast import CLOSE, HERO, LAB_INK, PROP, bird, blit, notes
from retrospeedlab.games.hushbeat.palette import BONE, DUSK, FOG, GOLD, INK, NIGHT, ORANGE, SLATE, WOOD
from retrospeedlab.games.shared.lab import FLOOR_Y, draw_bricks, draw_lab_room

ROOM = 9
BENCH_LEFT, BENCH_RIGHT, BENCH_TOP = 52, 132, 138
BIRD_SPOT = (90, BENCH_TOP)
JUNO_SPOT = (140, FLOOR_Y)
WIND_UNTIL, SINGS_FROM, SINGS_UNTIL = 30, 36, 132
CLOSE_BIRD, BIG = (100, 152), 4
TABLE_TOP = 150
PEEK = (196, 170)
SILENT_WIND, BEAK_OPEN, BEAK_SHUT = 50, 60, 150
SING_FLAP = 6


def bench(left: int, right: int, top: int, bottom: int) -> None:
    pyxel.rect(left, top, right - left, 5, WOOD)
    pyxel.line(left, top, right - 1, top, ORANGE)
    for leg in (left + 4, right - 8):
        pyxel.rect(leg, top + 5, 4, bottom - top - 5, WOOD)
    for spot, color in ((left + 8, SLATE), (left + 14, FOG), (right - 20, GOLD)):
        pyxel.rect(spot, top - 3, 4, 3, color)


def room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    bench(BENCH_LEFT, BENCH_RIGHT, BENCH_TOP, FLOOR_Y)
    singing = SINGS_FROM <= clock < SINGS_UNTIL
    hop = 2 if singing and clock // SING_FLAP % 2 else 0
    bird(BIRD_SPOT[0], BIRD_SPOT[1] - hop, HERO, singing and clock // SING_FLAP % 2 == 0, min(clock, WIND_UNTIL))
    notes(BIRD_SPOT[0] + 10, BIRD_SPOT[1] - 22, clock - SINGS_FROM, (16, (SINGS_UNTIL - SINGS_FROM) // 16), 1)
    name = "Juno side" if clock < WIND_UNTIL or clock // 24 % 4 else "Juno side step"
    blit(name, *JUNO_SPOT, True, HERO)


def silent(clock: int) -> None:
    pyxel.cls(INK)
    draw_bricks(LAB_INK, 0, 0, pyxel.width, 150)
    pyxel.dither(0.35)
    pyxel.circ(CLOSE_BIRD[0], TABLE_TOP - 30, 60, GOLD)
    pyxel.dither(1.0)
    pyxel.line(CLOSE_BIRD[0], 0, CLOSE_BIRD[0], 28, SLATE)
    pyxel.tri(CLOSE_BIRD[0] - 14, 40, CLOSE_BIRD[0] + 14, 40, CLOSE_BIRD[0], 28, NIGHT)
    pyxel.circ(CLOSE_BIRD[0], 41, 3, GOLD)
    sink = 3 if clock > BEAK_OPEN + 30 else 0
    blit("Juno side", PEEK[0], PEEK[1] + sink, True, CLOSE)
    pyxel.rect(0, TABLE_TOP, pyxel.width, pyxel.height - TABLE_TOP, WOOD)
    pyxel.line(0, TABLE_TOP, pyxel.width, TABLE_TOP, ORANGE)
    pyxel.line(0, TABLE_TOP + 26, pyxel.width, TABLE_TOP + 26, DUSK)
    opened = BEAK_OPEN <= clock < BEAK_SHUT
    bird(*CLOSE_BIRD, BIG, opened, min(clock, SILENT_WIND))
    if opened:
        puff = clock - BEAK_OPEN
        pyxel.dither(max(0.0, 1 - puff / 40))
        pyxel.circ(CLOSE_BIRD[0] + 34 + puff // 3, CLOSE_BIRD[1] - 26 - puff // 4, 2 + puff // 12, FOG)
        pyxel.dither(1.0)


WINDOW = (28, 52, 56, 60)
STOOP_X, BEAT, STEP = 112, 18, 16
NODS = (30, 46)
LEAVES = 70


def amaro_window() -> None:
    x, y, width, height = WINDOW
    pyxel.rect(x - 4, y - 4, width + 8, height + 8, WOOD)
    pyxel.rect(x, y, width, height, GOLD)
    pyxel.dither(0.5)
    pyxel.rect(x, y, width, height, BONE)
    pyxel.dither(1.0)
    blit("Amaro cry", x + width // 2, y + height, False, PROP)
    pyxel.rect(x + width // 2 - 1, y, 2, height, WOOD)


def promise(clock: int) -> None:
    pyxel.cls(NIGHT)
    draw_bricks(LAB_INK, 0, 20, pyxel.width, FLOOR_Y)
    amaro_window()
    pyxel.rect(0, FLOOR_Y, pyxel.width, pyxel.height - FLOOR_Y, DUSK)
    pyxel.line(0, FLOOR_Y, pyxel.width, FLOOR_Y, SLATE)
    if clock < LEAVES:
        nod = 3 if any(start <= clock < start + 8 for start in NODS) else 0
        blit("Juno side", STOOP_X, FLOOR_Y - nod, True, HERO)
        return
    beats, since = divmod(clock - LEAVES, BEAT)
    slide = min(since, 6) * STEP // 6
    x = STOOP_X + beats * STEP + slide
    blit("Juno side step" if since < 6 else "Juno side", x, FLOOR_Y - (3 if since < 6 else 0), False, HERO)
    if since < 6:
        pyxel.circb(x, FLOOR_Y + 4, 6 + since, GOLD)
