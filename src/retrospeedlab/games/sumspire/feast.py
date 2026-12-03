from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, triple, word
from retrospeedlab.games.sumspire.codes import CLOSE, FEAST, GAIN, GULP, NEAR_MISS, OPEN, STAR, UNLOCK, WARDEN
from retrospeedlab.games.sumspire.effects import banner, popup, shake, signal, spark, swallow
from retrospeedlab.games.sumspire.foes import foe_box, foe_center, foe_value, living, sprite_size
from retrospeedlab.games.sumspire.glub import Glub
from retrospeedlab.games.sumspire.harm import clash, hurt
from retrospeedlab.games.sumspire.layout import (
    BEST_CHAIN,
    BEST_GAIN,
    CHAIN,
    CHAIN_TIMER,
    CLOSE_CALLS,
    DOOR_OPEN,
    EATEN,
    FOE_KIND,
    FOE_NEAR,
    FOE_X,
    FOE_Y,
    POWER,
    TOTAL_EATEN,
)
from retrospeedlab.games.sumspire.tuning import CHAIN_FRAMES, GULP_FRAMES, NEAR_MARGIN, POWER_LIMIT

UNLOCK_SHAKE = 10
GULP_SHAKE = 3
COUNT_LIMIT = 0xFFFF
CHAIN_LIMIT = 99
STAR_OFFSETS = ((-6, -4), (6, -4), (-4, 6), (4, 6))
POPUP_LIFT = 6


def power_of(ram: Memory) -> int:
    return triple(ram, POWER)


def chain(ram: bytearray) -> None:
    ram[CHAIN] = min(CHAIN_LIMIT, ram[CHAIN] + 1) if ram[CHAIN_TIMER] else 1
    ram[CHAIN_TIMER] = CHAIN_FRAMES
    ram[BEST_CHAIN] = max(ram[BEST_CHAIN], ram[CHAIN])


def feed(ram: bytearray, glub: Glub, value: int, x: int, y: int) -> None:
    before = power_of(ram)
    set_triple(ram, POWER, min(POWER_LIMIT, before + value))
    set_triple(ram, BEST_GAIN, max(triple(ram, BEST_GAIN), value))
    ram[EATEN] = min(255, ram[EATEN] + 1)
    set_word(ram, TOTAL_EATEN, min(COUNT_LIMIT, word(ram, TOTAL_EATEN) + 1))
    popup(ram, x, y - POPUP_LIFT, value, GAIN)
    chain(ram)
    glub.lunge_ready, glub.gulp = 1, GULP_FRAMES
    signal(ram, FEAST if value * 2 >= before else GULP)
    shake(ram, GULP_SHAKE)
    for offset_x, offset_y in STAR_OFFSETS:
        spark(ram, glub.center_x + offset_x - 4, glub.center_y + offset_y - 4, STAR)


def eat(ram: bytearray, base: int, glub: Glub) -> None:
    kind = ram[base + FOE_KIND]
    x, y = foe_center(ram, base)
    ram[base + FOE_KIND] = 0
    swallow(ram, word(ram, base + FOE_X), ram[base + FOE_Y], kind)
    feed(ram, glub, foe_value(ram, base), x, y - sprite_size(kind) // 2)
    if kind == WARDEN:
        ram[DOOR_OPEN] = 1
        banner(ram, OPEN)
        signal(ram, UNLOCK)
        shake(ram, UNLOCK_SHAKE)


def foe_rect(ram: Memory, base: int, margin: int) -> tuple[int, int, int, int]:
    left, top, width, height = foe_box(ram[base + FOE_KIND])
    x, y = word(ram, base + FOE_X) + left - margin, ram[base + FOE_Y] + top - margin
    return x, y, width + 2 * margin, height + 2 * margin


def meet(ram: bytearray, base: int, glub: Glub) -> None:
    value, power = foe_value(ram, base), power_of(ram)
    source = foe_center(ram, base)[0]
    if power > value:
        eat(ram, base, glub)
    elif power == value:
        clash(ram, glub, source, value)
    else:
        hurt(ram, glub, source, value)


def brush(ram: bytearray, base: int, glub: Glub) -> None:
    near = power_of(ram) <= foe_value(ram, base) and glub.overlaps(*foe_rect(ram, base, NEAR_MARGIN))
    if ram[base + FOE_NEAR] and not near and not glub.invulnerable:
        ram[CLOSE_CALLS] = min(255, ram[CLOSE_CALLS] + 1)
        popup(ram, glub.center_x, glub.top - POPUP_LIFT, 0, NEAR_MISS)
        signal(ram, CLOSE)
    ram[base + FOE_NEAR] = int(near)


def resolve_contacts(ram: bytearray, glub: Glub) -> None:
    for base in living(ram):
        if glub.overlaps(*foe_rect(ram, base, 0)):
            ram[base + FOE_NEAR] = 0
            meet(ram, base, glub)
        else:
            brush(ram, base, glub)
