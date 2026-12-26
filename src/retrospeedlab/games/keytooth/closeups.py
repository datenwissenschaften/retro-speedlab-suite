import pyxel

from retrospeedlab.games.keytooth.cast import CLOSE, FULL_SET, LAB_INK, PROP, UNBITTEN, blit, key, move, tumbler, walk
from retrospeedlab.games.keytooth.draw import glow, solid_tile
from retrospeedlab.games.keytooth.flourish import hearts, notes
from retrospeedlab.games.keytooth.keyring import board, jingle, key_ring, nail
from retrospeedlab.games.keytooth.palette import BONE, GOLD, INK, ROSE
from retrospeedlab.games.keytooth.sheet import spot
from retrospeedlab.games.keytooth.tuning import START_TEETH
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import draw_bricks

BOARD_TOP = 58
PEG, RING_NAIL = (78, 66), (164, 66)
LOVE_FROM = 70
LOCK_X, LOCK_Y, LOCK_SCALE = 168, 104, 6
BITES, CLICK, RISES = 62, 74, 96
FLOOR_LINE = 172
SOCKETS_Y, SOCKET_STEP = 186, 12
TOOTH_FLIES = Move(("Tooth",), 4, (124, 128), (52, 170), CLICK, CLICK + 34, 50, False, 2)
LUNGE: tuple[Move, ...] = (
    *walk((-20, FLOOR_LINE), (84, FLOOR_LINE), (0, 44), "Tine side", False),
    move("Tine down", (84, FLOOR_LINE), (84, FLOOR_LINE), (44, BITES), 0, False),
    move("Tine bite", (84, FLOOR_LINE), (110, FLOOR_LINE), (BITES, CLICK), 0, False),
    move("Tine bite", (110, FLOOR_LINE), (96, FLOOR_LINE), (CLICK, CLICK + 10), 8, False),
    move("Tine side", (96, FLOOR_LINE), (96, FLOOR_LINE), (CLICK + 10, 170), 0, False),
)


def family(clock: int) -> None:
    pyxel.cls(INK)
    draw_bricks(LAB_INK, 0, 0, pyxel.width, 200)
    board(24, BOARD_TOP, 208, 14)
    nail(*PEG)
    nail(*RING_NAIL)
    key_ring(*RING_NAIL, 3, clock, FULL_SET)
    jingle(RING_NAIL[0], RING_NAIL[1] + 40, clock, BONE)
    notes(RING_NAIL[0] + 40, RING_NAIL[1] + 40, clock - 16, 20, GOLD)
    key("Tine side", (PEG[0], PEG[1] - 3 + 16 * CLOSE), CLOSE, UNBITTEN, False)
    hearts(PEG[0] + 36, PEG[1] + 34, clock - LOVE_FROM, ROSE)


def sockets(clock: int) -> None:
    left = (pyxel.width - FULL_SET * SOCKET_STEP) // 2
    for index in range(FULL_SET):
        lost = index > START_TEETH or (index == START_TEETH and clock >= CLICK)
        blit("Socket" if lost else "Tooth", left + index * SOCKET_STEP + 4, SOCKETS_Y, False, PROP)


def door_lock(clock: int) -> None:
    lock = spot("Keyhole")
    lift = min(80, max(0, clock - RISES) * 2)
    size = 16 * LOCK_SCALE
    left, top = LOCK_X - size // 2, LOCK_Y - size // 2
    if clock >= CLICK:
        glow(LOCK_X, LOCK_Y, 40 + clock % 3, GOLD, 0.3)
        pyxel.rect(left, top, size, size, GOLD)
        pyxel.dither(0.5)
        pyxel.rect(left + 12, top + 12, size - 24, size - 24, BONE)
        pyxel.dither(1.0)
        for ray in range(5):
            pyxel.line(left + 8 + ray * 20, top + size, left - 20 + ray * 34, FLOOR_LINE + 12, GOLD)
    pyxel.clip(left, top, size, size)
    if CLICK <= clock < CLICK + 12 and clock % 4 < 2:
        pyxel.pal(GOLD, BONE)
    pyxel.blt(LOCK_X - 8, LOCK_Y - 8 - lift, lock.bank, lock.x, lock.y, 16, 16, scale=LOCK_SCALE)
    pyxel.pal()
    pyxel.clip()


def bite(clock: int) -> None:
    pyxel.cls(INK)
    for x in range(0, pyxel.width, 16):
        for y in range(0, FLOOR_LINE, 16):
            solid_tile("Wall", x, y)
        solid_tile("Floor", x, FLOOR_LINE)
    door_lock(clock)
    tumbler(LUNGE, clock, UNBITTEN if clock < CLICK else START_TEETH)
    if TOOTH_FLIES.shown(clock):
        blit("Tooth", *TOOTH_FLIES.place(clock), clock // 3 % 2 == 0, 2)
    sockets(clock)
