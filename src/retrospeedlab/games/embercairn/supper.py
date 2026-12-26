import pyxel

from retrospeedlab.games.embercairn.cast import CLOSE, HERO, PROP, blit
from retrospeedlab.games.embercairn.hearthside import TABLE_TOP, bowl_steam, draw_hearthside, table, warming
from retrospeedlab.games.embercairn.intro_scenes import ROOM
from retrospeedlab.games.embercairn.kitchen import DAWN_INK
from retrospeedlab.games.embercairn.palette import FROST, INK, SLATE
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

SOL_X, WICK_X = 214, 148
SEATED = TABLE_TOP + 12
THAWED, SERVES, SERVED, HOPS = 56, 90, 122, 132
BOWL = Move(("Bowl",), 4, (SOL_X - 20, TABLE_TOP + 1), (WICK_X + 18, TABLE_TOP + 1), SERVES, SERVED, 14, False, HERO)
WICK_HOP = Move(("Wick down",), 4, (WICK_X, SEATED), (WICK_X, SEATED), HOPS, HOPS + 16, 10, False, CLOSE)
HEART_EVERY, HEART_RISE = 14, 50
LIGHT_ON, FRONT_DOOR_OPENS = 109, 84


def sol(clock: int) -> None:
    if clock < THAWED:
        pyxel.pal(SLATE, FROST)
        blit("Sol cold 1" if clock // 4 % 2 else "Sol cold 2", SOL_X + clock // 2 % 2, SEATED, True, CLOSE)
        pyxel.pal()
        return
    blit("Sol serve" if SERVES - 10 <= clock < SERVED + 6 else "Sol glad", SOL_X, SEATED, True, CLOSE)
    if clock < SERVES:
        warming(SOL_X, TABLE_TOP - 46, clock)


def hearts(clock: int) -> None:
    for beat in range(3):
        rise = clock - HOPS - beat * HEART_EVERY
        if 0 < rise < HEART_RISE:
            sway = round(pyxel.sin(rise * 8) * 4)
            blit("Heart", WICK_X + 2 + sway, TABLE_TOP - 52 - rise, False, PROP)


def supper(clock: int) -> None:
    draw_hearthside(1.0, clock)
    sol(clock)
    if WICK_HOP.shown(clock):
        x, y = WICK_HOP.place(clock)
        blit("Wick down", x, y, False, CLOSE)
    else:
        blit("Wick down", WICK_X, SEATED + clock // 30 % 2, False, CLOSE)
    table()
    if clock < SERVES:
        blit("Bowl", *BOWL.start, False, HERO)
    elif BOWL.shown(clock):
        blit("Bowl", *BOWL.place(clock), False, HERO)
    else:
        blit("Bowl", *BOWL.end, False, HERO)
        bowl_steam(BOWL.end[0], clock)
    hearts(clock)


def homeward(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, DAWN_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    if clock < FRONT_DOOR_OPENS:
        x = -8 + (FRONT_DOOR_X + FRONT_DOOR_WIDTH // 2 + 8) * clock // FRONT_DOOR_OPENS
        blit("Wick side", x, QUAY_Y - clock // 5 % 2, False, PROP)
