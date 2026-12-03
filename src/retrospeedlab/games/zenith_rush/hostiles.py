import pyxel

from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush.boss import boss_of, boss_x, boss_y, phase_of, winding_up
from retrospeedlab.games.zenith_rush.bullets import LANE_BASES, striking
from retrospeedlab.games.zenith_rush.codes import ENTERING, FENCE, FIGHTING, STORM
from retrospeedlab.games.zenith_rush.foe_moves import storm_striking, storm_warning
from retrospeedlab.games.zenith_rush.foes import FOE_BASES, KINDS, foe_x, foe_y
from retrospeedlab.games.zenith_rush.palette import (
    BLUE,
    CRIMSON,
    CYAN,
    GREEN,
    ORANGE,
    ORCHID,
    PEACH,
    SILVER,
    STEEL,
    TEAL,
    VIOLET,
    WHITE,
    YELLOW,
)
from retrospeedlab.games.zenith_rush.sprites import animation, blit, blit_tinted, blit_white
from retrospeedlab.games.zenith_rush.tuning import FENCE_HALF_GAP, LANE_HALF_WIDTH

SCREEN_WIDTH, SCREEN_BOTTOM = 256, 240
NODE_INSET = 4
BOLT_STEP = 12
BOLT_SWING = 4
WARN_DASH = 6
ARMOUR_TINT = {
    VIOLET: STEEL,
    BLUE: STEEL,
    CYAN: SILVER,
    CRIMSON: SILVER,
    ORANGE: SILVER,
    YELLOW: WHITE,
    GREEN: STEEL,
    TEAL: STEEL,
    ORCHID: SILVER,
    PEACH: SILVER,
}


def draw_fence(ram: bytes, base: int, frame: int) -> None:
    y, gap = foe_y(ram, base), foe_x(ram, base)
    spans = ((0, gap - FENCE_HALF_GAP), (gap + FENCE_HALF_GAP, SCREEN_WIDTH))
    core = WHITE if frame % 4 < 2 else CRIMSON
    for left, right in spans:
        pyxel.line(left, y - 1, right - 1, y - 1, ORCHID)
        pyxel.line(left, y, right - 1, y, core)
        pyxel.line(left, y + 1, right - 1, y + 1, ORCHID)
        for x in (left + NODE_INSET, right - NODE_INSET - 1):
            blit(f"Fence node {animation(frame, 2)}", x, y)


def draw_bolt(x: int, top: int, frame: int) -> None:
    previous = (x, top)
    for y in range(top + BOLT_STEP, SCREEN_BOTTOM + BOLT_STEP, BOLT_STEP):
        point = (x + ((y // BOLT_STEP + frame // 2) % 3 - 1) * BOLT_SWING, y)
        pyxel.line(previous[0], previous[1], point[0], point[1], WHITE)
        pyxel.line(previous[0] + 1, previous[1], point[0] + 1, point[1], YELLOW)
        previous = point
    pyxel.rectb(x - LANE_HALF_WIDTH, top, LANE_HALF_WIDTH * 2, SCREEN_BOTTOM - top, YELLOW if frame % 2 else WHITE)


def draw_warning(x: int, top: int, frame: int) -> None:
    for y in range(top + frame % WARN_DASH, SCREEN_BOTTOM, WARN_DASH * 2):
        pyxel.line(x - LANE_HALF_WIDTH, y, x - LANE_HALF_WIDTH, y + WARN_DASH - 2, CRIMSON)
        pyxel.line(x + LANE_HALF_WIDTH - 1, y, x + LANE_HALF_WIDTH - 1, y + WARN_DASH - 2, CRIMSON)


def draw_storm_column(ram: bytes, base: int, frame: int) -> None:
    x, y = foe_x(ram, base), foe_y(ram, base)
    if storm_warning(ram, base):
        draw_warning(x, y + 8, frame)
    elif storm_striking(ram, base):
        draw_bolt(x, y + 8, frame)


def draw_foe(ram: bytes, base: int, kind: int, frame: int) -> None:
    name = f"{KINDS[kind].name} {animation(frame + base, 2)}"
    x, y = foe_x(ram, base), foe_y(ram, base)
    if ram[base + at.FOE_FLASH]:
        blit_white(name, x, y)
    else:
        blit(name, x, y)


def draw_foes(ram: bytes, frame: int, grounded: bool) -> None:
    for base in FOE_BASES:
        kind = ram[base + at.FOE_KIND]
        if not kind or KINDS[kind].grounded != grounded:
            continue
        if kind == FENCE:
            draw_fence(ram, base, frame)
            continue
        if kind == STORM:
            draw_storm_column(ram, base, frame)
        draw_foe(ram, base, kind, frame)


def draw_lanes(ram: bytes, frame: int) -> None:
    for base in LANE_BASES:
        timer, x = ram[base + at.LANE_TIMER], ram[base + at.LANE_X]
        if striking(timer):
            draw_bolt(x, 0, frame)
        elif timer:
            draw_warning(x, 0, frame)


def draw_boss(ram: bytes, frame: int) -> None:
    if ram[at.BOSS_STATE] not in (ENTERING, FIGHTING):
        return
    boss = boss_of(ram)
    name = f"{boss.sprite} {2 if winding_up(ram) and frame % 6 < 3 else 1}"
    x, y = boss_x(ram), boss_y(ram)
    if ram[at.BOSS_FLASH] and frame % 2:
        blit_white(name, x, y)
    elif phase_of(ram).armored:
        blit_tinted(name, x, y, ARMOUR_TINT)
    else:
        blit(name, x, y)
    if winding_up(ram):
        pyxel.circb(x, y + 10, 4 + frame % 4, VIOLET if frame % 2 else YELLOW)
