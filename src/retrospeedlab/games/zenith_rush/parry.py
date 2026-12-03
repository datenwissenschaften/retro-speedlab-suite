from retrospeedlab.games.shared.pad import A
from retrospeedlab.games.shared.ram import set_byte, set_word, word
from retrospeedlab.games.zenith_rush.boss import boss_box, hurt_boss
from retrospeedlab.games.zenith_rush.bullets import BULLET_BASES, LANE_BASES, bullet_x, bullet_y, striking
from retrospeedlab.games.zenith_rush.codes import PARRY, REFLECTED, STORM, SWING
from retrospeedlab.games.zenith_rush.effects import PARRY_POPUP, chain, popup, shake, signal
from retrospeedlab.games.zenith_rush.foe_moves import storm_striking
from retrospeedlab.games.zenith_rush.foes import FOE_BASES, KINDS, foe_x, foe_y
from retrospeedlab.games.zenith_rush.kills import crack_foe
from retrospeedlab.games.zenith_rush.layout import (
    BULLET_KIND,
    BULLET_VX,
    BULLET_VY,
    FOE_KIND,
    LANE_TIMER,
    LANE_X,
    PARRIES,
    PARRY_CAUGHT,
    PARRY_COOLDOWN,
    PARRY_GLOW,
    PARRY_TIMER,
    SHIP_X,
    SHIP_Y,
)
from retrospeedlab.games.zenith_rush.trig import heading, velocity
from retrospeedlab.games.zenith_rush.tuning import (
    BOLT_PARRY_DAMAGE,
    LANE_HALF_WIDTH,
    PARRY_GLOW_FRAMES,
    PARRY_RADIUS,
    PARRY_WHIFF,
    PARRY_WINDOW,
    REFLECT_SPEED,
    SHAKE_PARRY,
)

STRAIGHT_UP = (0, -1)
PARRY_LIMIT = 9999
FAR = 1 << 20


def target_of(ram: bytes | bytearray, x: int, y: int) -> tuple[int, int]:
    best, aim = FAR, STRAIGHT_UP
    for base in FOE_BASES:
        kind = ram[base + FOE_KIND]
        if kind and KINDS[kind].target and foe_y(ram, base) < y:
            dx, dy = foe_x(ram, base) - x, foe_y(ram, base) - y
            if dx * dx + dy * dy < best:
                best, aim = dx * dx + dy * dy, (dx, dy)
    box = boss_box(ram)
    if box is not None and (box[0] - x) ** 2 + (box[1] - y) ** 2 < best:
        aim = (box[0] - x, box[1] - y)
    return aim


def reflect(ram: bytearray, base: int) -> None:
    x, y = bullet_x(ram, base), bullet_y(ram, base)
    vx, vy = velocity(heading(*target_of(ram, x, y)), REFLECT_SPEED)
    ram[base + BULLET_KIND] = REFLECTED
    set_byte(ram, base + BULLET_VX, vx)
    set_byte(ram, base + BULLET_VY, vy)


def within_ring(ram: bytes | bytearray, x: int, y: int) -> bool:
    dx, dy = x - ram[SHIP_X], y - ram[SHIP_Y]
    return dx * dx + dy * dy <= PARRY_RADIUS * PARRY_RADIUS


def catch_bullets(ram: bytearray) -> int:
    caught = 0
    for base in BULLET_BASES:
        kind = ram[base + BULLET_KIND]
        if kind and kind != REFLECTED and within_ring(ram, bullet_x(ram, base), bullet_y(ram, base)):
            reflect(ram, base)
            caught += 1
    return caught


def catch_bolts(ram: bytearray) -> int:
    caught = 0
    for base in FOE_BASES:
        if ram[base + FOE_KIND] == STORM and storm_striking(ram, base):
            if abs(foe_x(ram, base) - ram[SHIP_X]) < LANE_HALF_WIDTH < ram[SHIP_Y] - foe_y(ram, base):
                crack_foe(ram, base, BOLT_PARRY_DAMAGE)
                caught += 1
    for base in LANE_BASES:
        if striking(ram[base + LANE_TIMER]) and abs(ram[base + LANE_X] - ram[SHIP_X]) < LANE_HALF_WIDTH:
            ram[base + LANE_TIMER] = 0
            hurt_boss(ram, BOLT_PARRY_DAMAGE)
            caught += 1
    return caught


def celebrate(ram: bytearray, caught: int) -> None:
    x, y = ram[SHIP_X], ram[SHIP_Y]
    if not ram[PARRY_GLOW]:
        popup(ram, x, y - 8, PARRY_POPUP)
    ram[PARRY_CAUGHT], ram[PARRY_TIMER], ram[PARRY_GLOW] = 1, PARRY_WINDOW, PARRY_GLOW_FRAMES
    set_word(ram, PARRIES, min(PARRY_LIMIT, word(ram, PARRIES) + caught))
    shake(ram, SHAKE_PARRY)
    signal(ram, PARRY)
    chain(ram, x, y, 0, caught)


def swing(ram: bytearray, pressed: int) -> None:
    ram[PARRY_COOLDOWN] = max(0, ram[PARRY_COOLDOWN] - 1)
    ram[PARRY_GLOW] = max(0, ram[PARRY_GLOW] - 1)
    if pressed & A and not ram[PARRY_COOLDOWN] and not ram[PARRY_TIMER]:
        ram[PARRY_TIMER], ram[PARRY_CAUGHT] = PARRY_WINDOW, 0
        signal(ram, SWING)


def guard(ram: bytearray) -> None:
    if not ram[PARRY_TIMER]:
        return
    caught = catch_bullets(ram) + catch_bolts(ram)
    if caught:
        celebrate(ram, caught)
    ram[PARRY_TIMER] -= 1
    if not ram[PARRY_TIMER]:
        ram[PARRY_COOLDOWN] = 0 if ram[PARRY_CAUGHT] else PARRY_WHIFF
