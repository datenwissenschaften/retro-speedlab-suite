import pyxel

from retrospeedlab.games.embercairn.cast import CLOSE, HERO, SHIVER, WALK, act, blit, breath, walk
from retrospeedlab.games.embercairn.fells import POSTS, quay
from retrospeedlab.games.embercairn.hearthside import TABLE_TOP, bowl_steam, draw_hearthside, table, wall, warming
from retrospeedlab.games.embercairn.kitchen import LAB_INK, stove
from retrospeedlab.games.embercairn.palette import BONE, DUSK, FROST, INK, MIST, NIGHT, PEAT, SLATE
from retrospeedlab.games.embercairn.sheet import FONT
from retrospeedlab.games.embercairn.winter import frost, frosted_window, snow
from retrospeedlab.games.shared.font import write
from retrospeedlab.games.shared.lab import FLOOR_Y, draw_lab_room, draw_steam

ROOM = 13
STOVE_X = 96
DIES, WAKES = 100, 112
SOL_ROUND = walk(WALK, (-16, 176), (200, 176), (0, 200), HERO)
POLE_REACH = (14, -46)
FROZEN_WALK = walk(SHIVER, (290, TABLE_TOP + 12), (212, TABLE_TOP + 12), (0, 70), CLOSE)
THAWS = 96
GLASS_X, GLASS_Y, GLASS_WIDTH, GLASS_HEIGHT = 40, 26, 140, 124
TUBE_X, TUBE_TOP, TUBE_BOTTOM, CHILLS = 18, 40, 140, 130


def stove_out(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    frosted_window(LAB_INK, min(1.0, clock / 160), clock)
    heat = max(0.0, 0.7 - clock / (DIES * 1.4))
    stove(STOVE_X, FLOOR_Y, 1, heat, clock, 22)
    if clock > DIES:
        draw_steam(STOVE_X + 17, FLOOR_Y - 30, clock - DIES, LAB_INK)
    if clock < WAKES:
        blit("Wick kneel", 66, FLOOR_Y + clock // 30 % 2, False, HERO)
        return
    shiver = clock // 2 % 2 if clock < WAKES + 40 else 0
    blit("Wick side", 66 + shiver, FLOOR_Y, False, HERO)
    breath(80, FLOOR_Y - 20, clock, 1)


def rounds(clock: int) -> None:
    x, _ = SOL_ROUND.place(clock)
    quay(tuple(x + POLE_REACH[0] >= post for post in POSTS), clock)
    hand = (x + 6, 176 - 14)
    tip = (x + POLE_REACH[0], 176 + POLE_REACH[1])
    pyxel.line(*hand, *tip, INK)
    pyxel.circ(*tip, 1 + clock // 4 % 2, BONE)
    act(SOL_ROUND, clock)
    breath(x + 8, 176 - 22, clock, 1)


def thaw(clock: int) -> None:
    draw_hearthside(1.0, clock)
    frozen = clock < THAWS
    if frozen:
        pyxel.pal(SLATE, FROST)
    if clock < FROZEN_WALK.finish:
        act(FROZEN_WALK, clock)
    else:
        blit("Sol cold 1" if frozen else "Sol glad", 212, TABLE_TOP + 12 + clock // 40 % 2, True, CLOSE)
    pyxel.pal()
    if clock >= FROZEN_WALK.finish:
        warming(212, TABLE_TOP - 46, clock)
    table()
    blit("Bowl", 172, TABLE_TOP + 1, False, HERO)
    bowl_steam(172, clock)


def thermometer(clock: int) -> None:
    drop = min(clock, CHILLS) * (TUBE_BOTTOM - TUBE_TOP - 30) // CHILLS
    pyxel.rect(TUBE_X - 4, TUBE_TOP - 4, 13, TUBE_BOTTOM - TUBE_TOP + 16, PEAT)
    pyxel.rect(TUBE_X, TUBE_TOP, 5, TUBE_BOTTOM - TUBE_TOP, BONE)
    pyxel.circ(TUBE_X + 2, TUBE_BOTTOM + 2, 4, FROST)
    pyxel.rect(TUBE_X + 1, TUBE_TOP + 20 + drop, 3, TUBE_BOTTOM - TUBE_TOP - 20 - drop, FROST)
    for tick in range(TUBE_TOP + 4, TUBE_BOTTOM, 10):
        pyxel.line(TUBE_X + 5, tick, TUBE_X + 6, tick, INK)
    write(FONT, TUBE_X - 2, TUBE_BOTTOM + 10, "-10" if clock >= CHILLS else "", MIST, 1)


def ten_below(clock: int) -> None:
    pyxel.cls(INK)
    wall()
    pyxel.rect(GLASS_X - 6, GLASS_Y - 6, GLASS_WIDTH + 12, GLASS_HEIGHT + 12, INK)
    pyxel.rect(GLASS_X, GLASS_Y, GLASS_WIDTH, GLASS_HEIGHT, NIGHT)
    sill = GLASS_Y + GLASS_HEIGHT
    pyxel.clip(GLASS_X, GLASS_Y, GLASS_WIDTH, GLASS_HEIGHT)
    for x, rise in ((GLASS_X + 20, 30), (GLASS_X + 80, 44), (GLASS_X + 130, 26)):
        pyxel.tri(x - 50, sill, x + 50, sill, x, sill - rise, MIST)
    pyxel.clip()
    snow(GLASS_X, GLASS_Y, GLASS_WIDTH, GLASS_HEIGHT, clock, 34)
    frost(GLASS_X, GLASS_Y, GLASS_WIDTH, GLASS_HEIGHT, min(1.0, 0.2 + clock / 140))
    pyxel.rect(GLASS_X + GLASS_WIDTH // 2 - 2, GLASS_Y, 4, GLASS_HEIGHT, DUSK)
    pyxel.rect(GLASS_X, GLASS_Y + GLASS_HEIGHT // 2 - 2, GLASS_WIDTH, 4, DUSK)
    thermometer(clock)
    stove(196, 198, 1, 0.0, clock, 0)
