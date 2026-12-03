import math
from dataclasses import dataclass

from retrospeedlab.games.embercairn.codes import (
    BLAZE,
    COLD_BANNER,
    DENY,
    FIZZLE,
    GUST,
    KINDLE,
    LIGHT,
    OAK,
    SPARK,
    WIDEN,
)
from retrospeedlab.games.embercairn.effects import banner, burst
from retrospeedlab.games.embercairn.layout import (
    CAIRN_FUEL,
    CAIRN_X,
    CAIRN_Y,
    CARRIED,
    COLD,
    COLD_NEXT,
    COLD_SLOTS,
    DENY_TIMER,
    RING_ANGLE,
    UPGRADES,
)
from retrospeedlab.games.embercairn.tuning import (
    BASE_FLAMES,
    BASE_SPIN,
    CAIRN_COST,
    DENY_FRAMES,
    OAK_FUEL,
    RING_RADIUS,
    WIDEN_STEP,
)
from retrospeedlab.games.embercairn.tuning import (
    CAIRN_FUEL as FULL_FUEL,
)
from retrospeedlab.games.shared.ram import Memory, set_word, word

UNIT = 64
TURN = 256
COSINE = tuple(round(math.cos(math.tau * step / TURN) * UNIT) for step in range(TURN))
QUARTER_TURN = TURN // 4
BYTE = 0xFF
BAND_SLACK = 6
LIGHT_SPREAD = 8


@dataclass(slots=True, frozen=True)
class Ring:
    x: int
    y: int
    radius: int
    flames: tuple[tuple[int, int], ...]
    damage: int


def cosine(angle: int) -> int:
    return COSINE[angle & BYTE]


def sine(angle: int) -> int:
    return cosine(angle - QUARTER_TURN)


def lit(ram: Memory) -> bool:
    return word(ram, CAIRN_FUEL) > 0


def flame_count(ram: Memory) -> int:
    return BASE_FLAMES + ram[UPGRADES + KINDLE]


def ring_radius(ram: Memory) -> int:
    return RING_RADIUS + WIDEN_STEP * ram[UPGRADES + WIDEN]


def full_fuel(ram: Memory) -> int:
    return FULL_FUEL + OAK_FUEL * ram[UPGRADES + OAK]


def cairn_cost(ram: Memory) -> int:
    return CAIRN_COST if lit(ram) else 0


def flame_points(ram: Memory) -> tuple[tuple[int, int], ...]:
    x, y, radius, count, angle = ram[CAIRN_X], ram[CAIRN_Y], ring_radius(ram), flame_count(ram), ram[RING_ANGLE]
    turns = (angle + index * TURN // count for index in range(count))
    return tuple((x + cosine(turn) * radius // UNIT, y + sine(turn) * radius // UNIT) for turn in turns)


def ring_of(ram: Memory) -> Ring | None:
    if not lit(ram):
        return None
    flames = flame_points(ram)
    return Ring(ram[CAIRN_X], ram[CAIRN_Y], ring_radius(ram), flames, 1 + ram[UPGRADES + BLAZE])


def scorched(ring: Ring, x: int, y: int, reach: int) -> bool:
    dx, dy = x - ring.x, y - ring.y
    near, far = max(0, ring.radius - reach - BAND_SLACK), ring.radius + reach + BAND_SLACK
    if not near * near <= dx * dx + dy * dy <= far * far:
        return False
    return any(abs(x - fx) < reach and abs(y - fy) < reach for fx, fy in ring.flames)


def go_cold(ram: bytearray) -> None:
    slot = ram[COLD_NEXT] % COLD_SLOTS
    ram[COLD + slot * 2], ram[COLD + slot * 2 + 1] = ram[CAIRN_X], ram[CAIRN_Y]
    ram[COLD_NEXT] = (slot + 1) % COLD_SLOTS
    set_word(ram, CAIRN_FUEL, 0)


def light(ram: bytearray, hero: tuple[int, int]) -> int:
    cost = cairn_cost(ram)
    if ram[CARRIED] < cost:
        ram[DENY_TIMER] = DENY_FRAMES
        return DENY
    ram[CARRIED] -= cost
    if lit(ram):
        go_cold(ram)
    ram[CAIRN_X], ram[CAIRN_Y] = hero
    set_word(ram, CAIRN_FUEL, full_fuel(ram))
    burst(ram, hero[0], hero[1], SPARK, LIGHT_SPREAD)
    return LIGHT


def burn_ring(ram: bytearray) -> int:
    if not lit(ram):
        return 0
    ram[RING_ANGLE] = (ram[RING_ANGLE] + BASE_SPIN + ram[UPGRADES + GUST]) & BYTE
    set_word(ram, CAIRN_FUEL, word(ram, CAIRN_FUEL) - 1)
    if lit(ram):
        return 0
    go_cold(ram)
    banner(ram, COLD_BANNER, 0)
    return FIZZLE
