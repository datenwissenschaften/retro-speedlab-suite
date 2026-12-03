from collections.abc import Iterator

from retrospeedlab.games.drumfort.cast import FOES
from retrospeedlab.games.drumfort.codes import FERROX, HOP, WALK
from retrospeedlab.games.drumfort.layout import (
    FOE_AUX,
    FOE_FROM,
    FOE_HP,
    FOE_KIND,
    FOE_LANE,
    FOE_SHIELD,
    FOE_SIZE,
    FOE_SLOTS,
    FOE_STATE,
    FOE_TIMER,
    FOE_X,
)
from retrospeedlab.games.drumfort.layout import FOES as FOE_TABLE
from retrospeedlab.games.drumfort.tuning import BOSS_FIRST_HOP, HOP_EVERY, SPAWN_X, SUB
from retrospeedlab.games.shared.ram import Memory, set_word, word

FOE_BASES = tuple(range(FOE_TABLE, FOE_TABLE + FOE_SLOTS * FOE_SIZE, FOE_SIZE))


def foe_x(ram: Memory, base: int) -> int:
    return word(ram, base + FOE_X) // SUB


def foe_front(ram: Memory, base: int) -> int:
    return foe_x(ram, base) - FOES[ram[base + FOE_KIND]].half_width


def foe_hp(ram: Memory, base: int) -> int:
    return word(ram, base + FOE_HP)


def live_foes(ram: Memory) -> Iterator[int]:
    return (base for base in FOE_BASES if ram[base + FOE_KIND])


def foes_in_lane(ram: Memory, lane: int) -> Iterator[int]:
    return (base for base in live_foes(ram) if ram[base + FOE_LANE] == lane)


def foes_between(ram: Memory, lane: int, left: int, right: int) -> list[int]:
    return [base for base in foes_in_lane(ram, lane) if left <= foe_x(ram, base) <= right]


def table_full(ram: Memory) -> bool:
    return all(ram[base + FOE_KIND] for base in FOE_BASES)


def any_foes(ram: Memory) -> bool:
    return any(True for _ in live_foes(ram))


def spawn_foe(ram: bytearray, kind: int, lane: int, x: int) -> None:
    free = [base for base in FOE_BASES if not ram[base + FOE_KIND]]
    if not free:
        raise RuntimeError("Drumfort has no free foe slot; a wave holds more foes than the field")
    base, foe = free[0], FOES[kind]
    ram[base : base + FOE_SIZE] = bytes(FOE_SIZE)
    ram[base + FOE_KIND], ram[base + FOE_LANE], ram[base + FOE_STATE] = kind, lane, WALK
    ram[base + FOE_SHIELD] = foe.shield
    ram[base + FOE_AUX] = BOSS_FIRST_HOP if kind == FERROX else HOP_EVERY
    set_word(ram, base + FOE_HP, foe.hp)
    set_word(ram, base + FOE_X, x * SUB)


def start_hop(ram: bytearray, base: int, lane: int, frames: int) -> None:
    ram[base + FOE_FROM], ram[base + FOE_LANE] = ram[base + FOE_LANE], lane
    ram[base + FOE_STATE], ram[base + FOE_TIMER] = HOP, frames


def spawn_at_gate(ram: bytearray, kind: int, lane: int) -> None:
    spawn_foe(ram, kind, lane, SPAWN_X)
