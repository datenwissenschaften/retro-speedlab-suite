from retrospeedlab.games.hailward.beam import Beam, covers, gain_charge
from retrospeedlab.games.hailward.boats import boat_at, hit_boat
from retrospeedlab.games.hailward.codes import (
    BURST,
    CHIP,
    FOAM,
    GLITTER,
    HAIL,
    KNOT,
    MELT,
    SHARD,
    SHATTER,
    SPLASH,
    STEAM,
)
from retrospeedlab.games.hailward.effects import burst, particle, signal
from retrospeedlab.games.hailward.layout import (
    HAIL_HP,
    HAIL_KIND,
    HAIL_SIZE,
    HAIL_SLOTS,
    HAIL_VX,
    HAIL_VY,
    HAIL_X,
    HAIL_Y,
    HAILSTONES,
    MELTED,
    WAVE_CLOCK,
    WIND,
)
from retrospeedlab.games.hailward.tuning import (
    COAST_EDGE,
    KNOT_BURST_Y,
    KNOT_CHIPS,
    SCREEN_WIDTH,
    SEA_LINE,
    SUBPIXELS,
    VILLAGE_TOP,
)
from retrospeedlab.games.hailward.village import hit_village
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, word

RADII = {HAIL: 2, CHIP: 1, SHARD: 3, KNOT: 5}
HEALTH = {HAIL: 14, CHIP: 4, SHARD: 40, KNOT: 50}
DAMAGE = {HAIL: 1, CHIP: 1, SHARD: 2, KNOT: 2}
CHARGES = {HAIL: 1, CHIP: 1, SHARD: 2, KNOT: 3}
HEAVY = frozenset({SHARD, KNOT})
CHIP_SPEEDS = (-6, 6, -3, 3, 0)
CHIP_FALL = 12
STEAM_EVERY = 4
WORD = 0xFFFF


def hail_base(slot: int) -> int:
    return HAILSTONES + slot * HAIL_SIZE


def active_hail(ram: Memory) -> list[int]:
    return [hail_base(slot) for slot in range(HAIL_SLOTS) if ram[hail_base(slot) + HAIL_KIND]]


def hail_spot(ram: Memory, base: int) -> tuple[int, int]:
    return word(ram, base + HAIL_X) // SUBPIXELS, word(ram, base + HAIL_Y) // SUBPIXELS


def drop_hail(ram: bytearray, kind: int, spot: tuple[int, int], velocity: tuple[int, int]) -> None:
    empty = [hail_base(slot) for slot in range(HAIL_SLOTS) if not ram[hail_base(slot) + HAIL_KIND]]
    if not empty:
        return
    base = empty[0]
    ram[base + HAIL_KIND], ram[base + HAIL_HP] = kind, HEALTH[kind]
    set_word(ram, base + HAIL_X, spot[0] * SUBPIXELS + SUBPIXELS // 2)
    set_word(ram, base + HAIL_Y, spot[1] * SUBPIXELS)
    set_byte(ram, base + HAIL_VX, velocity[0])
    set_byte(ram, base + HAIL_VY, velocity[1])


def count_melted(ram: bytearray) -> None:
    set_word(ram, MELTED, min(WORD, word(ram, MELTED) + 1))


def scatter_chips(ram: bytearray, spot: tuple[int, int], count: int) -> None:
    for speed in CHIP_SPEEDS[:count]:
        drop_hail(ram, CHIP, spot, (speed, CHIP_FALL))


def break_hail(ram: bytearray, base: int) -> None:
    kind, spot = ram[base + HAIL_KIND], hail_spot(ram, base)
    ram[base : base + HAIL_SIZE] = bytes(HAIL_SIZE)
    count_melted(ram)
    gain_charge(ram, CHARGES[kind])
    if kind == SHARD:
        burst(ram, GLITTER, spot, 8, 8)
        scatter_chips(ram, spot, 2)
        signal(ram, SHATTER)
        return
    burst(ram, STEAM, spot, 3 if kind == KNOT else 2, 3)
    signal(ram, MELT)


def vaporize(ram: bytearray, base: int) -> None:
    spot = hail_spot(ram, base)
    ram[base : base + HAIL_SIZE] = bytes(HAIL_SIZE)
    count_melted(ram)
    burst(ram, STEAM, spot, 2, 4)


def heat_hail(ram: bytearray, base: int, heat: int) -> None:
    ram[base + HAIL_HP] = max(0, ram[base + HAIL_HP] - heat)
    if word(ram, WAVE_CLOCK) % STEAM_EVERY == 0:
        x, y = hail_spot(ram, base)
        particle(ram, STEAM, (x, y - 2), (0, -3), 10)
    if not ram[base + HAIL_HP]:
        break_hail(ram, base)


def burst_knot(ram: bytearray, base: int) -> None:
    spot = hail_spot(ram, base)
    ram[base : base + HAIL_SIZE] = bytes(HAIL_SIZE)
    burst(ram, GLITTER, spot, 6, 6)
    scatter_chips(ram, spot, KNOT_CHIPS)
    signal(ram, BURST)


def land(ram: bytearray, base: int) -> bool:
    kind, (x, y) = ram[base + HAIL_KIND], hail_spot(ram, base)
    if x < COAST_EDGE and y >= VILLAGE_TOP:
        hit_village(ram, x, DAMAGE[kind])
    elif (boat := boat_at(ram, x, y)) >= 0:
        hit_boat(ram, boat, DAMAGE[kind])
    elif y >= SEA_LINE:
        burst(ram, FOAM, (x, SEA_LINE), 4 if kind in HEAVY else 2, 4)
        if kind in HEAVY:
            signal(ram, SPLASH)
    else:
        return False
    ram[base : base + HAIL_SIZE] = bytes(HAIL_SIZE)
    return True


def fall(ram: bytearray, base: int) -> bool:
    kind = ram[base + HAIL_KIND]
    drift = signed_byte(ram, WIND) // (2 if kind in HEAVY else 1)
    x = word(ram, base + HAIL_X) + signed_byte(ram, base + HAIL_VX) + drift
    if not 0 <= x < SCREEN_WIDTH * SUBPIXELS:
        ram[base : base + HAIL_SIZE] = bytes(HAIL_SIZE)
        return False
    set_word(ram, base + HAIL_X, x)
    set_word(ram, base + HAIL_Y, word(ram, base + HAIL_Y) + ram[base + HAIL_VY])
    if kind == KNOT and word(ram, base + HAIL_Y) // SUBPIXELS >= KNOT_BURST_Y:
        burst_knot(ram, base)
        return False
    return not land(ram, base)


def update_hail(ram: bytearray, beam: Beam, flare: Beam | None) -> None:
    for base in active_hail(ram):
        if not fall(ram, base):
            continue
        x, y = hail_spot(ram, base)
        radius = RADII[ram[base + HAIL_KIND]]
        if flare is not None and covers(flare, x, y, radius):
            vaporize(ram, base)
        elif covers(beam, x, y, radius):
            heat_hail(ram, base, beam.heat)
