import pyxel

from retrospeedlab.games.saltskid.cast import CLOSE, FIGURE, LAB_INK, PROP, WALK, act, blit, hearts, notes, walker
from retrospeedlab.games.saltskid.loft import NEEDLE_X, ROSA_SEAT, TABLE_TOP, table, walls
from retrospeedlab.games.saltskid.palette import INK, RED, SALT, UMBER
from retrospeedlab.games.saltskid.rig import SHIRTS, Sail, patched
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import ADVANCE, write_shadowed
from retrospeedlab.games.shared.lab import (
    FRONT_DOOR_WIDTH,
    FRONT_DOOR_X,
    FRONT_DOOR_Y,
    QUAY_Y,
    draw_lab_front,
    front_window,
)

ROOM = 11
DRAPE = Sail(66, 150, 178, 132, 0)
NAME, NAME_LEFT, NAME_Y = "PELL", 92, 166
ARRIVES, HANDED, CHEERS, SINGS, SEWS, STITCH = 56, 84, 88, 128, 132, 14
PELL_SPOT, CUP_SPOT = (228, 176), (100, TABLE_TOP)
PELL_ARRIVES = walker(WALK, (290, 176), PELL_SPOT, (0, ARRIVES))
CUP_ARC = Move(("Trophy",), 4, (216, 150), CUP_SPOT, ARRIVES, HANDED, 30, False, PROP)
LIGHT_ON, DOOR_OPENS = 109, 84
HOME_WALK = Move(WALK, 6, (-8, QUAY_Y), (128, QUAY_Y), 0, DOOR_OPENS, 0, False, PROP)


def stitched(clock: int) -> int:
    return min(len(NAME), max(0, (clock - SEWS) // STITCH + 1))


def rosa(clock: int) -> str:
    if clock < ARRIVES:
        return "Rosa sad"
    if clock < CHEERS:
        return "Rosa"
    if clock < SINGS:
        return "Rosa glad"
    return "Rosa sing" if clock // 14 % 2 else "Rosa"


def the_cup(clock: int) -> None:
    walls(clock, False, 0.3)
    blit(rosa(clock), *ROSA_SEAT, False, CLOSE)
    table(clock, 1 if clock < ARRIVES or clock >= SEWS else 0)
    patched(DRAPE, len(SHIRTS))
    letters = stitched(clock)
    write_shadowed(FONT, NAME_LEFT, NAME_Y, NAME[:letters], (RED, SALT), 1)
    if SEWS <= clock < SEWS + len(NAME) * STITCH:
        pyxel.line(NEEDLE_X, TABLE_TOP - 10, NAME_LEFT + letters * ADVANCE, NAME_Y, SALT)
    act(PELL_ARRIVES, clock)
    if clock >= ARRIVES:
        blit("Pell stand", *PELL_SPOT, True, FIGURE)
    if clock < ARRIVES:
        blit("Trophy", PELL_ARRIVES.place(clock)[0] - 12, TABLE_TOP, False, PROP)
    act(CUP_ARC, clock)
    if clock >= HANDED:
        blit("Trophy", *CUP_SPOT, False, PROP)
    if clock >= SINGS:
        notes(ROSA_SEAT[0] + 10, ROSA_SEAT[1] - 34, clock - SINGS, 18)
        hearts(PELL_SPOT[0], 128, clock - SINGS - 20)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    if clock >= LIGHT_ON:
        x, y = front_window(ROOM)
        pyxel.tri(x + 2, y + 5, x + 8, y + 5, x + 5, y + 10, UMBER)
        pyxel.rect(x + 4, y + 10, 3, 3, UMBER)
        pyxel.rect(x + 3, y + 13, 5, 1, UMBER)
