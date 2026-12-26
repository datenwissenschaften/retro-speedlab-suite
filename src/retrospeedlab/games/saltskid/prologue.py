import pyxel

from retrospeedlab.games.saltskid.cast import CLOSE, FIGURE, LAB_INK, act, blit, notes, walker
from retrospeedlab.games.saltskid.loft import ROSA_SEAT, table, walls
from retrospeedlab.games.saltskid.palette import NIGHT, OCHRE, SALT, SKY, TEAL, UMBER
from retrospeedlab.games.saltskid.rig import SHIRTS, Sail, patched, yacht
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.saltskid.title import draw_flat, draw_sky
from retrospeedlab.games.shared.font import write_shadowed
from retrospeedlab.games.shared.lab import FLOOR_Y, draw_lab_room

ROOM = 11
FRAME_SAIL = Sail(96, 92, 162, 50, 0)
PATCH_EVERY, FIRST_PATCH = 22, 12
PELL_SEAT, HAND = (64, FLOOR_Y), (72, 160)
PILE_X = 18
GROUND = 172
PARKED, PARKED_SAIL = 70, Sail(78, 92, 150, -38, 0)
MARSHAL_IN, LAUGHS = 64, 72
MARSHAL_MOVES = (walker(("Marshal walk", "Marshal stand"), (290, GROUND), (212, GROUND), (12, MARSHAL_IN)),)
HA_EVERY, HA_RISE = 18, 40


def sewn(clock: int) -> int:
    return min(len(SHIRTS), max(0, (clock - FIRST_PATCH) // PATCH_EVERY + 1))


def workshop(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    patches = sewn(clock)
    pyxel.rect(FRAME_SAIL.mast - 10, FRAME_SAIL.foot + 2, 22, 4, OCHRE)
    patched(FRAME_SAIL, patches)
    for shirt in range(len(SHIRTS) - patches):
        pyxel.rect(PILE_X, FLOOR_Y - 4 - shirt * 4, 22, 4, SHIRTS[-1 - shirt])
        pyxel.line(PILE_X, FLOOR_Y - 4 - shirt * 4, PILE_X + 21, FLOOR_Y - 4 - shirt * 4, NIGHT)
    pulling = clock // 10 % 2 and patches < len(SHIRTS)
    blit("Pell stitch" if pulling else "Pell sit", *PELL_SEAT, False, FIGURE)
    hand = (HAND[0], HAND[1] - 8) if pulling else HAND
    seam = FRAME_SAIL.top + patches * (FRAME_SAIL.foot - FRAME_SAIL.top) // len(SHIRTS) - 2
    if patches < len(SHIRTS):
        pyxel.line(*hand, FRAME_SAIL.mast + 6, seam, SALT)
    since = (clock - FIRST_PATCH) % PATCH_EVERY
    if since < 6 and clock >= FIRST_PATCH:
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            pyxel.pset(FRAME_SAIL.mast + 14 + dx, seam + dy, SALT)


def singing(clock: int) -> None:
    walls(clock, True, 0.35)
    bob = clock // 28 % 2
    blit("Rosa sing" if clock // 14 % 2 else "Rosa", ROSA_SEAT[0], ROSA_SEAT[1] + bob, False, CLOSE)
    table(clock, 2)
    notes(ROSA_SEAT[0] + 10, ROSA_SEAT[1] - 34, clock - 8, 20)


def laughed(clock: int) -> None:
    draw_sky()
    draw_flat(0)
    patched(PARKED_SAIL, len(SHIRTS))
    yacht(PARKED, GROUND - 6, 34, (TEAL, SKY), "", False)
    blit("Rosa", 128, GROUND, False, FIGURE)
    blit("Pell down" if clock >= LAUGHS else "Pell stand", 152, GROUND, False, FIGURE)
    if clock < MARSHAL_IN:
        act(MARSHAL_MOVES[0], clock)
        return
    laugh = "Marshal laugh 1" if clock // 8 % 2 else "Marshal laugh 2"
    blit(laugh if clock >= LAUGHS else "Marshal stand", 212, GROUND - clock // 8 % 2, True, CLOSE)
    for ha in range(max(0, (clock - LAUGHS) // HA_EVERY + 1)):
        rise = clock - LAUGHS - ha * HA_EVERY
        if 0 <= rise < HA_RISE:
            write_shadowed(FONT, 172 + ha % 3 * 12 - rise // 4, 100 - rise, "HA!", (SALT, NIGHT), 1)


def hush(clock: int) -> None:
    walls(clock, True, 0.15 + 0.05 * (clock // 30 % 2))
    sigh = 1 if clock // 50 % 3 == 2 else 0
    blit("Rosa sad", ROSA_SEAT[0], ROSA_SEAT[1] + sigh, False, CLOSE)
    table(clock, 1)
    pyxel.rect(12, 160, 30, 16, UMBER)
    patched(Sail(14, 150, 174, 26, 0), len(SHIRTS))
