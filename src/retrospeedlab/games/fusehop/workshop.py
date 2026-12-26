import pyxel

from retrospeedlab.games.fusehop.cast import CLOSE, SMALL, WIDE, act, blit
from retrospeedlab.games.fusehop.cellar import LAB_INK, ROOM, cage, dust, rattling, shelf
from retrospeedlab.games.fusehop.palette import CLAY, INK, OCHRE, RUST, TIMBER
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import FLOOR_Y, draw_lab_room

BENCH_LEFT, BENCH_RIGHT, BENCH_TOP = 16, 124, 142
SATCHEL = (100, BENCH_TOP)
PACKED = ((20, 50), (60, 90), (100, 130))
SHELF_JARS = (28, 48, 68)
SHELF_X, SHELF_Y = 96, 78
STOOL_X = 220


def bench(clock: int) -> None:
    pyxel.rect(BENCH_LEFT, BENCH_TOP, BENCH_RIGHT - BENCH_LEFT, 6, TIMBER)
    pyxel.line(BENCH_LEFT, BENCH_TOP, BENCH_RIGHT - 1, BENCH_TOP, OCHRE)
    for leg in (BENCH_LEFT + 4, BENCH_RIGHT - 8):
        pyxel.rect(leg, BENCH_TOP + 6, 4, FLOOR_Y - BENCH_TOP - 6, TIMBER)


def satchel() -> None:
    x, y = SATCHEL
    pyxel.rect(x - 14, y - 16, 28, 16, CLAY)
    pyxel.rectb(x - 14, y - 16, 28, 16, INK)
    pyxel.line(x - 12, y - 22, x + 12, y - 22, RUST)
    pyxel.line(x - 12, y - 22, x - 14, y - 16, RUST)
    pyxel.line(x + 12, y - 22, x + 14, y - 16, RUST)


def workshop(clock: int) -> None:
    shaking = rattling(clock)
    if shaking:
        pyxel.camera(clock % 2, 0)
    draw_lab_room(ROOM, LAB_INK, clock)
    shelf(SHELF_X, SHELF_Y, WIDE, shaking, clock)
    bench(clock)
    for x in SHELF_JARS:
        blit("Jar", x, BENCH_TOP, False, SMALL)
    working = clock // 10 % 4 == 0
    blit("Ottie cheer" if working and not shaking else "Ottie stand", 106, FLOOR_Y, False, WIDE)
    if working and not shaking:
        for spark in range(3):
            pyxel.pset(86 + spark * 3, BENCH_TOP - 6 - (clock + spark) % 5, OCHRE)
    if shaking:
        dust(clock, 24)
    pyxel.camera()


PACK_MOVES = tuple(
    Move(("Jar",), 4, (x, BENCH_TOP), (SATCHEL[0], BENCH_TOP - 12), begin, finish, 30, False, SMALL)
    for x, (begin, finish) in zip(SHELF_JARS, PACKED, strict=True)
)


def packing(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    shelf(SHELF_X, SHELF_Y, WIDE, False, clock)
    bench(clock)
    for x, each in zip(SHELF_JARS, PACK_MOVES, strict=True):
        if clock < each.begin:
            blit("Jar", x, BENCH_TOP, False, SMALL)
        act(each, clock)
    satchel()
    reaching = any(each.shown(clock) for each in PACK_MOVES)
    turned = clock >= 150
    blit("Ottie cheer" if reaching else "Ottie stand", 136, FLOOR_Y, turned, CLOSE)
    pyxel.rect(STOOL_X - 10, 150, 20, FLOOR_Y - 150, TIMBER)
    pyxel.rect(STOOL_X - 13, 148, 26, 4, OCHRE)
    cage(STOOL_X, 148, 24, False)
    blit("Sunny hide", STOOL_X, 138, False, SMALL)
