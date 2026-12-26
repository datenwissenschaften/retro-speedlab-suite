import pyxel

from retrospeedlab.games.keytooth.cast import FULL_SET, HERO, LAB_INK, ROOM, UNBITTEN, key, move, tumbler, walk
from retrospeedlab.games.keytooth.flourish import hearts, sleepy, snow
from retrospeedlab.games.keytooth.keyring import board, key_ring, nail
from retrospeedlab.games.keytooth.palette import BONE, GOLD, INK, ROSE
from retrospeedlab.games.keytooth.sheet import FONT, spot
from retrospeedlab.games.keytooth.vault import warden
from retrospeedlab.games.shared import lab
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write_shadowed

BOARD_LEFT, BOARD_TOP, BOARD_WIDTH = 22, 118, 70
HOOK, RING_NAIL = (38, 126), (74, 126)
HANGING = (HOOK[0], HOOK[1] - 2 + 32)
WINK, AWAKE = 96, 124
COMES, GRABS, CARRIED, LEAVES, SLAMS = 20, 70, 90, 118, 128
WARDEN_SPOT = (124, 116)
ECHOES = (SLAMS, 150, 170)


def hook_board(ring: bool, clock: int) -> None:
    board(BOARD_LEFT, BOARD_TOP, BOARD_WIDTH, 12)
    nail(*HOOK)
    nail(*RING_NAIL)
    if ring:
        key_ring(*RING_NAIL, 1, clock, FULL_SET)


def hanging(name: str, clock: int, jiggle: int) -> None:
    sway = round(pyxel.sin(clock * 4) * jiggle)
    key(name, (HANGING[0] + sway, HANGING[1]), HERO, UNBITTEN, False)


def night(clock: int) -> None:
    lab.draw_lab_room(ROOM, LAB_INK, clock)
    hook_board(True, clock)
    if clock < WINK:
        hanging("Tine asleep", clock, 1)
        sleepy(HANGING[0] + 8, BOARD_TOP - 8, clock)
    else:
        hanging("Tine wink" if clock < AWAKE else "Tine down", clock, 3 if AWAKE <= clock < AWAKE + 16 else 1)
    if AWAKE <= clock < AWAKE + 24:
        write_shadowed(FONT, HANGING[0] + 12, HANGING[1] - 44 - (clock - AWAKE) // 6, "!", (GOLD, INK), 2)


def locked_door() -> None:
    lock = spot("Keyhole")
    pyxel.blt(lab.DOOR_X + 9, lab.DOOR_Y + 26, lock.bank, lock.x, lock.y, 16, 16, scale=2)


def slammed(clock: int) -> bool:
    return any(echo <= clock < echo + 8 for echo in ECHOES)


def swiped(clock: int) -> None:
    if slammed(clock):
        pyxel.camera(clock % 2 * 4 - 2, clock // 2 % 2 * 2 - 1)
    lab.draw_lab_room(ROOM, LAB_INK, clock)
    if clock < SLAMS:
        pyxel.rect(lab.DOOR_X, lab.DOOR_Y, lab.DOOR_WIDTH, lab.FLOOR_Y - lab.DOOR_Y, INK)
    else:
        locked_door()
    hook_board(clock < GRABS, clock)
    hanging("Tine hurt" if GRABS <= clock < SLAMS + 40 else "Tine down", clock, 3 if clock >= GRABS else 1)
    if COMES <= clock < LEAVES:
        x = WARDEN_SPOT[0] + max(0, clock - CARRIED) * 3
        warden(x, WARDEN_SPOT[1] + round(pyxel.sin(clock * 6) * 3), clock, 0)
        if clock >= GRABS:
            key_ring(x - 34, WARDEN_SPOT[1] - 4, 1, clock, FULL_SET)


HOP = move("Tine side", HANGING, (50, lab.FLOOR_Y), (20, 40), 20, False)
LOOK = (move("Tine up", (50, lab.FLOOR_Y), (50, lab.FLOOR_Y), (52, 100), 0, False),)
TO_DOOR = walk((50, lab.FLOOR_Y), (140, lab.FLOOR_Y), (106, 148), "Tine side", False)
VOW = (move("Tine bite", (140, lab.FLOOR_Y), (140, lab.FLOOR_Y), (148, 170), 0, False),)
OFF_THE_HOOK: tuple[Move, ...] = (
    move("Tine down", HANGING, HANGING, (0, 20), 0, False),
    HOP,
    move("Tine down", (50, lab.FLOOR_Y), (50, lab.FLOOR_Y), (40, 52), 0, False),
    *LOOK,
    move("Tine down", (50, lab.FLOOR_Y), (50, lab.FLOOR_Y), (100, 106), 0, False),
    *TO_DOOR,
    *VOW,
)


def hopping(clock: int) -> None:
    lab.draw_lab_room(ROOM, LAB_INK, clock)
    pyxel.clip(lab.WINDOW_X, lab.WINDOW_Y, lab.WINDOW_WIDTH, lab.WINDOW_HEIGHT)
    snow(clock, lab.WINDOW_Y, lab.WINDOW_Y + lab.WINDOW_HEIGHT, BONE)
    snow(clock + 97, lab.WINDOW_Y, lab.WINDOW_Y + lab.WINDOW_HEIGHT, BONE)
    pyxel.clip()
    locked_door()
    hook_board(False, clock)
    tumbler(OFF_THE_HOOK, clock, UNBITTEN)
    hearts(140, lab.FLOOR_Y - 36, clock - VOW[0].begin, ROSE)
