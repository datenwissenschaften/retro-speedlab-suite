import pyxel

from retrospeedlab.games.shared.lab import FLOOR_Y, draw_lab_room
from retrospeedlab.games.sumspire.cast import LAB_INK, act, blit, bowl, glub, hearts, move, pile, rings, still
from retrospeedlab.games.sumspire.palette import BLUE, BROWN, GOLD, MIST, ORANGE, WHITE
from retrospeedlab.games.sumspire.pantry import PILES, ROOM_FLOOR, SHELVES, TABLE_MIDDLE, draw_pantry, table

ROOM = 5
BITE, BITE_FRAMES = 40, 8
TOSS = 18
SACK_SPOT, TOSSER = (184, SHELVES[0] + 1), (160, SHELVES[0] + 1)
MOUSE_AT_TABLE, THIMBLE_HELD = (100, ROOM_FLOOR), (108, 150)
BOWLS = (TABLE_MIDDLE - 12, TABLE_MIDDLE + 12)
GLUB_COMES = move(glub(0, "jump", "fall"), ((290, ROOM_FLOOR), (170, ROOM_FLOOR)), (40, 110), 24, 3)
GLUB_GLAD = still(glub(0, "idle", "squash"), (170, ROOM_FLOOR), (110, 255), True, 3)
LID_ROLL = 120
SAD_SPOT, LAP, TEAR_EVERY = (150, SHELVES[0] + 1), (152, SHELVES[0] - 2), 70


def sharing(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    pyxel.rect(92, 122, 48, 4, BROWN)
    pyxel.line(92, 122, 139, 122, GOLD)
    pile(116, 123, 6, 1)
    turn, phase = divmod(clock, BITE)
    pyxel.circ(122, FLOOR_Y - 4, max(2, 6 - turn), ORANGE)
    pyxel.circ(121, FLOOR_Y - 5, max(1, 3 - turn // 2), GOLD)
    glub_bites, biting = turn % 2 == 0, phase < BITE_FRAMES
    pose = "gulp" if glub_bites and biting else "squash" if clock // 30 % 2 else "idle"
    blit(glub(0, pose)[0], 94 + 4 * (glub_bites and biting), FLOOR_Y, False, 3)
    mouse_bites = biting and not glub_bites
    blit("Mouse step" if mouse_bites else "Mouse", 150 - 3 * mouse_bites, FLOOR_Y, True, 2)
    if biting:
        blit("Crumb", 122 + phase, FLOOR_Y - 14 - phase, False, 1)
    hearts(122, FLOOR_Y - 40, clock - 120)


def stacking(clock: int) -> None:
    trips, phase = divmod(clock, TOSS)
    draw_pantry(min(9, trips), 0, 0, False, clock)
    blit("Sack", *SACK_SPOT, False, 1)
    blit("Mouse up" if phase < TOSS // 2 else "Mouse", *TOSSER, phase >= TOSS // 2, 2)
    if trips < 9 and phase < TOSS // 2:
        done = phase * 2
        x = TOSSER[0] - (TOSSER[0] - PILES[0]) * done // TOSS
        blit("Raisin" if trips % 4 == 3 else "Seed", x, TOSSER[1] - 26 - done * (TOSS - done) // 6, False, 2)


def supper(clock: int) -> None:
    draw_pantry(9, 0, 0, False, clock)
    table()
    for x in BOWLS:
        bowl(x, 158)
    ringing = clock < 110
    blit("Mouse ring" if ringing else "Mouse up", *MOUSE_AT_TABLE, False, 2)
    shake = ringing and clock // 3 % 2
    blit("Thimble", THIMBLE_HELD[0] + shake, THIMBLE_HELD[1], False, 2)
    rings(THIMBLE_HELD[0], THIMBLE_HELD[1] - 8, clock, 110)
    for each in (GLUB_COMES, GLUB_GLAD):
        act(each, clock)
    hearts(170, ROOM_FLOOR - 52, clock - 120)


def emptied(clock: int) -> None:
    draw_pantry(0, 6 + clock // 20 % 2 * 3, 0, True, clock)
    for crumb in range(12):
        x, y = 110 + crumb * 8, min(ROOM_FLOOR + 6, SHELVES[1] + 4 + crumb * 6) + crumb % 2 * 2
        pyxel.rect(x, y, 2, 2, GOLD if (clock // 8 + crumb) % 5 else WHITE)
    pyxel.dither(0.25)
    pyxel.tri(20, 92, 62, 92, 120, ROOM_FLOOR, GOLD)
    pyxel.dither(1.0)
    for mote in range(6):
        pyxel.pset(40 + mote * 13 + (clock // 6 + mote) % 5, 100 + (clock // 3 + mote * 17) % 70, WHITE)
    roll = min(clock, LID_ROLL)
    x = 40 + roll * 70 // LID_ROLL
    pyxel.elli(x - 6, ROOM_FLOOR - 4, 13, 5, GOLD)
    pyxel.line(x - 6 + roll // 4 % 12, ROOM_FLOOR - 3, x - 6 + roll // 4 % 12, ROOM_FLOOR, BROWN)


def bare(clock: int) -> None:
    draw_pantry(0, 0, clock // 18, False, clock)
    leaf = clock % 90
    pyxel.rect(24 + leaf // 4 + leaf // 6 % 3 * 2, 54 + leaf // 3, 2, 2, ORANGE)
    sigh = clock // 60 % 3 == 2
    blit("Mouse sad", SAD_SPOT[0], SAD_SPOT[1] + sigh, False, 4)
    blit("Thimble", LAP[0], LAP[1] + sigh, False, 2)
    tear = clock % TEAR_EVERY
    if clock > TEAR_EVERY // 2 and tear < TEAR_EVERY // 2:
        pyxel.rect(SAD_SPOT[0] + 6, SAD_SPOT[1] - 34 + tear // 3, 2, 3, BLUE)
        pyxel.pset(SAD_SPOT[0] + 6, SAD_SPOT[1] - 34 + tear // 3, MIST)
