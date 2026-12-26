import pyxel

from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front
from retrospeedlab.games.sumspire.cast import LAB_INK, act, blit, bowl, candle, glub, hearts, move, pile, rings
from retrospeedlab.games.sumspire.draw import centered, sprite_scaled
from retrospeedlab.games.sumspire.morning import BOWLS, MOUSE_AT_TABLE, ROOM, THIMBLE_HELD
from retrospeedlab.games.sumspire.palette import GOLD, INK, MIST
from retrospeedlab.games.sumspire.pantry import PILES, ROOM_FLOOR, SHELVES, STOCK, draw_pantry, glow, table
from retrospeedlab.games.sumspire.quest import hoard

SWALLOWED, SPILL, SPILLED = 60, 70, 26
CANDLE = BOWLS[1] + 2
MOUTH = (128, 140)
OPENS, OPENED, NOTICED = 10, 34, 50
SACK_IN = move(("Sack",), ((236, ROOM_FLOOR), (166, ROOM_FLOOR)), (60, 130), 0, 2)
PUSHER = 36
FILLED, RINGS_UNTIL, GIVEN, LANDED = 120, 140, 150, 176
RAISIN = move(("Raisin",), ((MOUSE_AT_TABLE[0] + 14, 150), (186, ROOM_FLOOR)), (GIVEN, LANDED), 40, 3)
WALKED, LIGHT_ON = 84, 104
WALK_HOME = (
    move(glub(0, "run", "idle"), ((-8, QUAY_Y), (128, QUAY_Y)), (0, WALKED), 0, 1),
    move(("Mouse",), ((-8, QUAY_Y - 11), (128, QUAY_Y - 11)), (0, WALKED), 0, 1),
)


def gulped(clock: int) -> None:
    hoard(clock)
    left = max(0, SWALLOWED - clock)
    if left:
        sprite_scaled("Hoard King afraid", MOUTH[0], 70 + clock, 2.0 * left / SWALLOWED)
    pose = "gulp" if clock < SPILL else "squash" if clock // 20 % 2 else "idle"
    blit(glub(2, pose)[0], 128, ROOM_FLOOR, False, 3)
    for item in range(max(0, clock - SPILL) // 4):
        done = min(SPILLED, clock - SPILL - item * 4)
        side = item % 2 * 2 - 1
        x = MOUTH[0] + side * (24 + item * 37 % 96) * done // SPILLED
        y = MOUTH[1] + (ROOM_FLOOR - MOUTH[1]) * done // SPILLED - 40 * done * (SPILLED - done) // SPILLED**2
        blit("Raisin" if item % 3 == 2 else "Seed", x, y, side < 0, 1)


def setting(stock: int, opened: int, clock: int) -> None:
    draw_pantry(stock, opened, 9, False, clock)
    glow(CANDLE, 150, clock)
    table()
    bowl(BOWLS[0], 158)
    candle(CANDLE, 158, clock)


def alone(clock: int) -> None:
    setting(0, 0, clock)
    blit("Mouse sad", MOUSE_AT_TABLE[0], MOUSE_AT_TABLE[1] + (clock // 60 % 3 == 2), True, 2)


def creak(clock: int) -> None:
    setting(0, min(OPENED, max(0, clock - OPENS) * OPENED // 50), clock)
    blit("Mouse up" if clock >= NOTICED else "Mouse sad", *MOUSE_AT_TABLE, clock < NOTICED, 2)
    if NOTICED <= clock < NOTICED + 40:
        centered(MOUSE_AT_TABLE[0] + 6, 124 - clock // 4 % 2, "!", GOLD, 2)
    act(SACK_IN, clock)
    if clock >= SACK_IN.finish:
        blit("Sack", *SACK_IN.end, False, 2)
    x = SACK_IN.place(clock)[0] + PUSHER
    pushing = clock < SACK_IN.finish
    pose = "lunge" if pushing else "squash" if clock // 6 % 2 else "idle"
    blit(glub(2, pose)[0], x, ROOM_FLOOR, True, 2)
    if not pushing:
        for drop in range(2):
            rise = (clock + drop * 9) % 18
            pyxel.rect(x - 14 + drop * 26 + (drop * 2 - 1) * rise // 3, 126 - rise + rise * rise // 18, 2, 2, MIST)


def filling(clock: int) -> None:
    stock = min(STOCK, max(0, clock - 10) * STOCK // (FILLED - 10))
    setting(stock, OPENED, clock)
    if stock < STOCK:
        shelf, column = divmod(stock // 9, len(PILES))
        blit("Star" if clock // 4 % 2 else "Star fading", PILES[column], SHELVES[shelf] - 30, False, 1)
    pile(BOWLS[0], 153, 3, 1)
    blit("Sack", SACK_IN.end[0], ROOM_FLOOR, False, 2)
    ringing = 20 <= clock < RINGS_UNTIL
    blit("Mouse ring" if ringing else "Mouse up", *MOUSE_AT_TABLE, False, 2)
    if ringing or clock < GIVEN:
        blit("Thimble", THIMBLE_HELD[0] + (ringing and clock // 3 % 2), THIMBLE_HELD[1], False, 2)
    rings(THIMBLE_HELD[0], THIMBLE_HELD[1] - 8, clock - 20, RINGS_UNTIL - 20)
    glad = clock >= LANDED and clock // 10 % 2
    blit(glub(2, "jump" if glad else "idle")[0], SACK_IN.end[0] + PUSHER, ROOM_FLOOR - 4 * glad, True, 2)
    act(RAISIN, clock)
    if clock >= LANDED:
        blit("Raisin", *RAISIN.end, False, 3)
    hearts(SACK_IN.end[0] + PUSHER, 116, clock - LANDED)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if WALKED <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    for each in WALK_HOME:
        act(each, clock)
