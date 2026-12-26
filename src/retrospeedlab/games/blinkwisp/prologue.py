import pyxel

from retrospeedlab.games.blinkwisp.cast import HERO, IDLE, PROP, WALK, blit, nell, notes, snores, wisp
from retrospeedlab.games.blinkwisp.fen_home import PILLOW_X, bedroom, blanket, clutch, curtains, sill, wall, window
from retrospeedlab.games.blinkwisp.nightscape import HOUSES, LAB_INK, harbour, keep, night_sky, shore
from retrospeedlab.games.blinkwisp.palette import BROWN, CYAN, DUSK, GOLD, INK, MIST, ORANGE, TEAL
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import DOOR_WIDTH, DOOR_X, DOOR_Y, FLOOR_Y, draw_lab_room

ROOM = 2
BENCH_LEFT, BENCH_RIGHT, BENCH_TOP = 96, 156, 140
LANTERN_X, JAR_X = 112, 140
ENTERS, BRIGHT, TRIMS = 56, 104, (80, 104)
LAB_MOVES = (
    nell(WALK, (176, FLOOR_Y), (84, FLOOR_Y), (0, ENTERS), True),
    nell(IDLE, (84, FLOOR_Y), (84, FLOOR_Y), (ENTERS, 180), False),
)
LIT_HOUSE, ZOOM = 4, 64
BED_WINDOW, BED_SIZE = (64, 36), (128, 112)
FACES = ("Fen awake", "Fen look", "Fen awake", "Fen wide")
VISTA_WINDOW, VISTA_SIZE, VISTA_SILL = (24, 92), (64, 52), 144
KEEP_X, KEEP_TOP, KEEP_BASE = 184, 40, 170
SLEEPY, ASLEEP, VOW, NELL_X = 70, 120, 150, 182
HUM_MOVES = (
    Move(("Nell hum", "Nell side"), 24, (NELL_X, 176), (NELL_X, 176), 0, VOW, 0, True, HERO),
    Move(("Nell promise",), 4, (NELL_X, 176), (NELL_X, 176), VOW, 230, 0, False, HERO),
)


def jar(x: int, y: int, clock: int, sleeping: bool) -> None:
    if sleeping:
        pyxel.pal(CYAN, TEAL)
    wisp(x, y - 6 - clock // 30 % 2, 0 if sleeping else clock, HERO)
    pyxel.pal()
    blit("Jar", x, y, False, HERO)


def lab(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    if clock < ENTERS:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    for leg in (BENCH_LEFT + 4, BENCH_RIGHT - 8):
        pyxel.rect(leg, BENCH_TOP, 4, FLOOR_Y - BENCH_TOP, INK)
    pyxel.rect(BENCH_LEFT, BENCH_TOP, BENCH_RIGHT - BENCH_LEFT, 6, DUSK)
    pyxel.line(BENCH_LEFT, BENCH_TOP, BENCH_RIGHT - 1, BENCH_TOP, ORANGE)
    pyxel.dither(0.2)
    pyxel.circ(LANTERN_X, BENCH_TOP - 16, 22 + clock // 5 % 2 + (8 if clock >= BRIGHT else 0), GOLD)
    pyxel.dither(1.0)
    blit("Lantern" if clock >= BRIGHT else "Lantern low", LANTERN_X, BENCH_TOP, False, HERO)
    for trim in TRIMS:
        if trim <= clock < trim + 8:
            blit("Glint", LANTERN_X + 2, BENCH_TOP - 26, False, PROP)
    jar(JAR_X, BENCH_TOP, clock, True)
    snores(JAR_X + 10, BENCH_TOP - 36, clock)


def in_bed(face: str) -> None:
    left, top = BED_WINDOW
    width, height = BED_SIZE
    wall(0, 0, pyxel.width, 200)
    window(left, top, BED_SIZE, DUSK)
    pyxel.rect(left + 22, top + 46, width - 44, height - 46, BROWN)
    pyxel.line(left + 22, top + 46, left + width - 23, top + 46, ORANGE)
    pyxel.elli(left + 26, top + 68, width - 52, 28, MIST)
    blit(face, left + width // 2, top + 104, False, 3)
    edge = top + (84 if face == "Fen wide" else 96)
    blanket(left + 14, edge, left + width - 14, top + height)
    clutch(left + width // 2, edge)
    curtains(left, top, BED_SIZE)
    sill(left, top + height, width)


def across(clock: int) -> None:
    if clock >= ZOOM:
        in_bed(FACES[(clock - ZOOM) // 24 % len(FACES)])
        return
    night_sky(clock, 150)
    shore(150, LIT_HOUSE)
    harbour(150, 200, clock)
    x, height = HOUSES[LIT_HOUSE]
    pyxel.circb(x + 12, 150 - height + 11, 9 + clock // 4 % 4, GOLD)


def vista(clock: int, light: float, fen: str) -> None:
    night_sky(clock, 160)
    keep(KEEP_X, KEEP_TOP, KEEP_BASE, light, clock)
    left, top = VISTA_WINDOW
    width, height = VISTA_SIZE
    if light > 0:
        pyxel.dither(0.15 * light)
        pyxel.tri(KEEP_X, KEEP_TOP + 10, left + width, top, left + width, VISTA_SILL, GOLD)
        pyxel.dither(1.0)
    wall(0, 76, 112, 200)
    pyxel.tri(-8, 76, 120, 76, 56, 44, INK)
    window(left, top, VISTA_SIZE, DUSK)
    pyxel.dither(0.3 * light)
    pyxel.rect(left, top, width, height, GOLD)
    pyxel.dither(1.0)
    blit(fen, left + width // 2, VISTA_SILL + 12, False, 3)
    wall(left - 5, VISTA_SILL, left + width + 5, VISTA_SILL + 16)
    sill(left, VISTA_SILL, width)


def nightlight(clock: int) -> None:
    vista(clock, 1.0, "Fen wave" if clock // 10 % 2 else "Fen")


def lullaby(clock: int) -> None:
    bedroom(GOLD)
    face = "Fen awake" if clock < SLEEPY else "Fen sleepy" if clock < ASLEEP else "Fen asleep"
    blit(face, PILLOW_X, 152, False, HERO)
    blanket(56, 146, 156, 164)
    jar(21, 146, clock, False)
    if clock < VOW:
        notes(NELL_X - 16, 136, clock - 8, 22)
    if clock >= ASLEEP:
        snores(PILLOW_X + 14, 118, clock)
