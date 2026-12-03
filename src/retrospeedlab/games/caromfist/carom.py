from retrospeedlab.games.caromfist.body import FOE_BASES, arena, foe_spot, sign
from retrospeedlab.games.caromfist.boss import boss_spot, hurt_boss
from retrospeedlab.games.caromfist.cargo import CARGO_BASES, cargo_spot, struck_cargo
from retrospeedlab.games.caromfist.codes import (
    CAROM,
    CAROM_BANNER,
    DUST,
    FLOORED,
    FLY,
    KNOCKOUT,
    NONE,
    SOLID,
    SPARK,
    STAR,
)
from retrospeedlab.games.caromfist.effects import banner, burst, popup, shake, signal
from retrospeedlab.games.caromfist.layout import (
    BEST_CAROM,
    BOSS_HP,
    CAROMS,
    DEFEATED,
    FOE_BOUNCES,
    FOE_FLASH,
    FOE_FLIGHT,
    FOE_HITS,
    FOE_HP,
    FOE_KIND,
    FOE_STATE,
    FOE_TIMER,
    FOE_VX,
    FOE_VY,
    FOE_X,
    FOE_Y,
    KOS,
)
from retrospeedlab.games.caromfist.tuning import (
    BELT_BOTTOM,
    BELT_TOP,
    BOSS_DEPTH,
    BOSS_HALF,
    BYTE_LIMIT,
    CARGO_DEPTH,
    CARGO_HALF,
    COUNT_LIMIT,
    FLIGHT_FRAMES,
    FLOOR_FRAMES,
    FLY_SPEED,
    HIT_DEPTH,
    HIT_WIDTH,
    MOST_BOUNCES,
    REBOUND_FRAMES,
    SHAKE_FRAMES,
)
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

LIFT = 10
FLASH_FRAMES = 6
BIG_CAROM = 3
BANNER_CAROM = 2


def launch(ram: bytearray, base: int, direction: int, rise: int, bounces: int) -> None:
    ram[base + FOE_STATE], ram[base + FOE_FLIGHT] = FLY, FLIGHT_FRAMES
    ram[base + FOE_BOUNCES], ram[base + FOE_HITS] = bounces, 0
    set_byte(ram, base + FOE_VX, direction * FLY_SPEED)
    set_byte(ram, base + FOE_VY, rise)


def bounce(ram: bytearray, base: int, loud: bool) -> int:
    bounces = min(MOST_BOUNCES, ram[base + FOE_BOUNCES] + 1)
    power = bounces + 1
    x, y = foe_spot(ram, base)
    ram[base + FOE_BOUNCES], ram[base + FOE_HP] = bounces, max(0, ram[base + FOE_HP] - power)
    ram[base + FOE_FLIGHT] = REBOUND_FRAMES if bounces < MOST_BOUNCES else 1
    ram[base + FOE_FLASH] = FLASH_FRAMES
    set_word(ram, CAROMS, min(COUNT_LIMIT, word(ram, CAROMS) + 1))
    ram[BEST_CAROM] = max(ram[BEST_CAROM], bounces)
    burst(ram, (x, y - LIFT), SPARK, 4 + bounces, 2)
    signal(ram, CAROM)
    if not loud:
        return power
    popup(ram, (x, y - LIFT * 2), power)
    if bounces >= BANNER_CAROM:
        banner(ram, CAROM_BANNER, bounces)
    if bounces >= BIG_CAROM:
        shake(ram, SHAKE_FRAMES)
    return power


def knock_out(ram: bytearray, base: int) -> None:
    burst(ram, foe_spot(ram, base), DUST, 10, 3)
    burst(ram, foe_spot(ram, base), STAR, 5, 2)
    ram[base + FOE_KIND] = NONE
    ram[DEFEATED] = min(BYTE_LIMIT, ram[DEFEATED] + 1)
    set_word(ram, KOS, min(COUNT_LIMIT, word(ram, KOS) + 1))
    signal(ram, KNOCKOUT)


def land(ram: bytearray, base: int) -> None:
    if not ram[base + FOE_HP]:
        knock_out(ram, base)
        return
    ram[base + FOE_STATE], ram[base + FOE_TIMER], ram[base + FOE_HITS] = FLOORED, FLOOR_FRAMES, 0
    set_byte(ram, base + FOE_VX, 0)
    burst(ram, foe_spot(ram, base), DUST, 5, 2)


def approaching(gap: int, closing: int) -> bool:
    return gap * closing > 0 or gap == 0


def strike_foes(ram: bytearray, base: int) -> None:
    x, y = foe_spot(ram, base)
    for other in FOE_BASES:
        if other == base or ram[other + FOE_KIND] == NONE or ram[other + FOE_STATE] not in SOLID:
            continue
        ox, oy = foe_spot(ram, other)
        flying = ram[other + FOE_STATE] == FLY
        vx, other_vx = signed_byte(ram, base + FOE_VX), signed_byte(ram, other + FOE_VX) if flying else 0
        if abs(ox - x) >= HIT_WIDTH or abs(oy - y) >= HIT_DEPTH or not approaching(ox - x, vx - other_vx):
            continue
        if flying:
            set_byte(ram, other + FOE_VX, vx)
        else:
            launch(ram, other, sign(vx), signed_byte(ram, base + FOE_VY), ram[base + FOE_BOUNCES])
        set_byte(ram, base + FOE_VX, other_vx if flying else -vx)
        bounce(ram, other, False)
        bounce(ram, base, True)
        set_word(ram, other + FOE_X, x + (sign(ox - x) or sign(vx)) * HIT_WIDTH)


def strike_boss(ram: bytearray, base: int) -> None:
    if not ram[BOSS_HP]:
        return
    (x, y), (bx, by) = foe_spot(ram, base), boss_spot(ram)
    vx = signed_byte(ram, base + FOE_VX)
    if abs(bx - x) >= BOSS_HALF + HIT_WIDTH // 2 or abs(by - y) >= BOSS_DEPTH or not approaching(bx - x, vx):
        return
    set_byte(ram, base + FOE_VX, -vx)
    hurt_boss(ram, bounce(ram, base, False), False, sign(vx))


def strike_cargo(ram: bytearray, base: int) -> None:
    x, y = foe_spot(ram, base)
    vx = signed_byte(ram, base + FOE_VX)
    for crate in CARGO_BASES:
        cx, cy = cargo_spot(ram, crate)
        near = abs(cx - x) < CARGO_HALF + HIT_WIDTH // 2 and abs(cy - y) < CARGO_DEPTH
        if ram[crate] and near and approaching(cx - x, vx):
            set_byte(ram, base + FOE_VX, -vx)
            struck_cargo(ram, crate)
            bounce(ram, base, True)
            return


def rebound_walls(ram: bytearray, base: int) -> None:
    left, right = arena(ram)
    x, y = foe_spot(ram, base)
    vx, vy = signed_byte(ram, base + FOE_VX), signed_byte(ram, base + FOE_VY)
    if not BELT_TOP <= y <= BELT_BOTTOM:
        ram[base + FOE_Y] = max(BELT_TOP, min(BELT_BOTTOM, y))
        set_byte(ram, base + FOE_VY, -vy)
        bounce(ram, base, True)
    if not left <= x <= right:
        set_word(ram, base + FOE_X, max(left, min(right, x)))
        set_byte(ram, base + FOE_VX, -vx)
        bounce(ram, base, True)


def fly(ram: bytearray, base: int) -> None:
    x = word(ram, base + FOE_X) + signed_byte(ram, base + FOE_VX)
    set_word(ram, base + FOE_X, max(0, x))
    ram[base + FOE_Y] = max(0, min(BYTE_LIMIT, ram[base + FOE_Y] + signed_byte(ram, base + FOE_VY)))
    rebound_walls(ram, base)
    strike_foes(ram, base)
    strike_boss(ram, base)
    strike_cargo(ram, base)
    if ram[base + FOE_KIND] == NONE:
        return
    ram[base + FOE_FLIGHT] = max(0, ram[base + FOE_FLIGHT] - 1)
    if not ram[base + FOE_FLIGHT]:
        land(ram, base)
