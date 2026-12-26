import pyxel

from retrospeedlab.games.keytooth.cast import FULL_SET, LAB_INK, UNBITTEN, move, tumbler, walk
from retrospeedlab.games.keytooth.keyring import key_ring
from retrospeedlab.games.keytooth.palette import BONE, BRASS, CLEAR_KEY, GOLD, INK, MIST, PLUM, RUST
from retrospeedlab.games.keytooth.sheet import spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import draw_bricks

DOOR_LEFT, DOOR_RIGHT = 120, 236
PLATE_LEFT, PLATE_TOP, PLATE_WIDTH, PLATE_HEIGHT = 136, 92, 84, 34
HOLE_STEP, SCAN_FROM, SCAN_EVERY = 11, 20, 8
GROUND = 196
LEAPS, BOUNCES, THINKS = 64, 78, 110
BUBBLE = (70, 52)
TRY_THE_DOOR: tuple[Move, ...] = (
    *walk((-20, GROUND), (70, GROUND), (0, 40), "Tine side", False),
    move("Tine down", (70, GROUND), (70, GROUND), (40, LEAPS), 0, False),
    move("Tine bite", (70, GROUND), (126, 150), (LEAPS, BOUNCES), 30, False),
    move("Tine hurt", (126, 150), (56, GROUND), (BOUNCES, BOUNCES + 20), 24, False),
    move("Tine hurt", (56, GROUND), (56, GROUND), (BOUNCES + 20, THINKS), 0, False),
    move("Tine up", (56, GROUND), (56, GROUND), (THINKS, 255), 0, False),
)


def back_door() -> None:
    pyxel.rect(DOOR_LEFT - 4, 0, DOOR_RIGHT - DOOR_LEFT + 8, GROUND + 4, INK)
    pyxel.rect(DOOR_LEFT, 0, DOOR_RIGHT - DOOR_LEFT, GROUND, PLUM)
    for plank in range(DOOR_LEFT + 18, DOOR_RIGHT, 18):
        pyxel.line(plank, 0, plank, GROUND - 1, INK)
    for band in (30, 160):
        pyxel.rect(DOOR_LEFT, band, DOOR_RIGHT - DOOR_LEFT, 6, BRASS)


def plate(clock: int) -> None:
    pyxel.rect(PLATE_LEFT - 1, PLATE_TOP - 1, PLATE_WIDTH + 2, PLATE_HEIGHT + 2, INK)
    pyxel.rect(PLATE_LEFT, PLATE_TOP, PLATE_WIDTH, PLATE_HEIGHT, BRASS)
    pyxel.line(PLATE_LEFT, PLATE_TOP, PLATE_LEFT + PLATE_WIDTH - 1, PLATE_TOP, GOLD)
    for hole in range(FULL_SET):
        x, y = PLATE_LEFT + 9 + hole * HOLE_STEP, PLATE_TOP + 13
        lit = SCAN_FROM + hole * SCAN_EVERY <= clock and clock // 6 % 2 == 0
        pyxel.circ(x, y, 3, GOLD if lit else RUST)
        pyxel.circ(x, y, 1, INK)
        pyxel.rect(x - 1, y + 1, 3, 6, INK)


def bubble(clock: int) -> None:
    if clock < THINKS:
        return
    x, y = BUBBLE
    for step, radius in enumerate((3, 5)):
        pyxel.circ(x - 6 + step * 4, y + 66 - step * 14, radius, BONE)
    pyxel.elli(x - 44, y - 30, 88, 64, INK)
    pyxel.elli(x - 42, y - 28, 84, 60, BONE)
    warden = spot("Lockwarden")
    pyxel.blt(x - 34, y - 18, warden.bank, warden.x, warden.y, 32, 32, CLEAR_KEY)
    key_ring(x + 16, y - 16, 1, clock, FULL_SET)
    pyxel.line(x - 6, y - 2, x + 8, y - 8, MIST)


def seven_locks(clock: int) -> None:
    pyxel.cls(INK)
    draw_bricks(LAB_INK, 0, 0, pyxel.width, GROUND)
    back_door()
    plate(clock)
    pyxel.rect(0, GROUND, pyxel.width, pyxel.height - GROUND, BONE)
    tumbler(TRY_THE_DOOR, clock, UNBITTEN)
    bubble(clock)
    if BOUNCES <= clock < BOUNCES + 16:
        for dx, dy in ((-10, -40), (12, -44), (0, -52)):
            pyxel.pset(130 + dx + clock % 3, 140 + dy, GOLD)
