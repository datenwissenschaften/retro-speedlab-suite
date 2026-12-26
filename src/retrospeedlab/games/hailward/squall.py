import math

import pyxel

from retrospeedlab.games.hailward.cast import PROP, STRIDE, blit, hailstones, steam_puff
from retrospeedlab.games.hailward.crownview import draw_body, draw_eyes
from retrospeedlab.games.hailward.palette import GULL, INK, LAMP, SLATE
from retrospeedlab.games.hailward.scene import draw_backdrop, draw_light, draw_shore, draw_weather
from retrospeedlab.games.hailward.sky import draw_bolt, flash_sky
from retrospeedlab.games.hailward.tuning import HORIZON, LANTERN_X, LANTERN_Y, TURN
from retrospeedlab.games.hailward.waves import CROWN_ROCK, FLOE_GATE, THUNDER_SHELF
from retrospeedlab.games.shared.cutscene import Move

ALL_LIT = 0xFF
SWEEP_FROM, SWEEP_REACH = 260, 160
FLOE_LANES = ((150, 2), (172, 3))
SQUALLS = 7
SQUALL_FROM, SQUALL_EVERY = 84, 12
SQUALL_Y = HORIZON - 8
BOLT_EVERY, BOLT_FRAMES = 64, 12
CROWN_HOME, CROWN_SPEED = 184, 2
THROWS = (60, 96, 132)
MELT_AT = 40
REST_AIM = 300
BOAT_IN = Move(("Dinghy",), STRIDE, (270, 186), (150, 186), 110, 200, 0, True, PROP)


def sweep(clock: int, speed: int) -> int:
    return SWEEP_FROM + round(pyxel.sin(clock * speed) * SWEEP_REACH)


def late(clock: int) -> None:
    draw_backdrop(FLOE_GATE, clock, 0)
    for lane, (y, pace) in enumerate(FLOE_LANES):
        x = 300 - (clock * pace // 4 + lane * 90) % 260
        blit("Floe", x, y, False, PROP)
    draw_light(sweep(clock, 2), 0, 0, clock)
    draw_shore(FLOE_GATE, ALL_LIT, 0, True)
    draw_weather(FLOE_GATE, sweep(clock, 2), 0, clock, 0)


def squall_cloud(x: int, y: int) -> None:
    for dx, radius in ((-7, 5), (0, 8), (8, 6)):
        pyxel.circ(x + dx, y - 2, radius, GULL)
        pyxel.circ(x + dx, y, radius, SLATE)
        pyxel.circ(x + dx, y + 3, radius - 3, INK)


def hail(clock: int) -> None:
    bolt = max(0, BOLT_FRAMES - clock % BOLT_EVERY)
    draw_backdrop(THUNDER_SHELF, clock, 2)
    flash_sky(bolt)
    draw_bolt(150 + clock // BOLT_EVERY * 37 % 90, bolt)
    for squall in range(min(SQUALLS, max(0, clock - SQUALL_FROM) // SQUALL_EVERY)):
        squall_cloud(256 - 15 - squall * 26, SQUALL_Y)
    draw_light(sweep(clock, 3), 1, 0, clock)
    hailstones(clock, 22, 5, 10, 200)
    draw_shore(THUNDER_SHELF, ALL_LIT, 0, True)
    draw_weather(THUNDER_SHELF, sweep(clock, 3), 1, clock, 2)


def thrown(clock: int, throw: int) -> tuple[int, int, int]:
    since = min(clock - THROWS[throw], MELT_AT)
    return since, CROWN_HOME + (throw - 1) * 24 - since, LANTERN_Y + since * 6 // 5


def aim_at(clock: int) -> int:
    for throw in range(len(THROWS)):
        since, x, y = thrown(clock, throw)
        if 0 <= since < MELT_AT:
            return round(math.atan2(y - LANTERN_Y, x - LANTERN_X) * TURN / math.tau)
    return REST_AIM


def crown(clock: int) -> None:
    draw_backdrop(CROWN_ROCK, clock, 0)
    x = max(CROWN_HOME, pyxel.width + 70 - clock * CROWN_SPEED)
    draw_light(aim_at(clock), 3, 0, clock)
    draw_body(x, clock)
    draw_eyes(x, clock, True)
    for throw, start in enumerate(THROWS):
        since, stone_x, stone_y = thrown(clock, throw)
        if 0 <= since < MELT_AT:
            blit("Hailstone", stone_x, stone_y, False, PROP)
        steam_puff(stone_x, stone_y, clock - start - MELT_AT)
    if BOAT_IN.shown(clock):
        bx, by = BOAT_IN.place(clock)
        blit("Dinghy", bx, by, True, PROP)
        pyxel.circb(bx, by - 6, 9 + clock // 6 % 2, LAMP)
    draw_shore(CROWN_ROCK, ALL_LIT, 0, True)
    draw_weather(CROWN_ROCK, aim_at(clock), 3, clock, 0)
