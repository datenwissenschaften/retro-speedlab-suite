from retrospeedlab.games.keytooth.body import travel
from retrospeedlab.games.keytooth.codes import CHOMP, DUST, FANG, KILL, PEEPER, SPARK
from retrospeedlab.games.keytooth.effects import burst, shake, signal, spark
from retrospeedlab.games.keytooth.foes import DROP_ODDS, DROP_ROLL, awake, foe_base, foe_body, foe_point, living
from retrospeedlab.games.keytooth.harm import hero_point, hurt, shielded
from retrospeedlab.games.keytooth.layout import BITE_HITS, FOE_FLASH, FOE_HP, FOE_KIND, KILLS, RNG
from retrospeedlab.games.keytooth.pickups import drop_tooth
from retrospeedlab.games.keytooth.pins import pin_bases, pin_point, snap_pin
from retrospeedlab.games.keytooth.plans import FloorPlan
from retrospeedlab.games.keytooth.tine import bite_point, bite_reach, biting, owns
from retrospeedlab.games.keytooth.tuning import CONTACT_REACH, COUNT_LIMIT, FOE_HALF, FOE_KNOCK, SUBPIXELS
from retrospeedlab.games.keytooth.tuning import FOE_FLASH as FLASH_FRAMES
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word, word

KILL_SHAKE = 4
BURST_SPREAD = 5
FANG_DAMAGE = 2


def within(first: tuple[int, int], second: tuple[int, int], reach: int) -> bool:
    return (first[0] - second[0]) ** 2 + (first[1] - second[1]) ** 2 < reach * reach


def sign(value: int) -> int:
    return (value > 0) - (value < 0)


def kill(ram: bytearray, slot: int) -> None:
    x, y = foe_point(ram, slot)
    kind = ram[foe_base(slot) + FOE_KIND]
    ram[foe_base(slot) + FOE_KIND] = 0
    set_word(ram, KILLS, min(COUNT_LIMIT, word(ram, KILLS) + 1))
    burst(ram, x, y, DUST, BURST_SPREAD)
    spark(ram, x, y, SPARK, 0)
    shake(ram, KILL_SHAKE)
    signal(ram, KILL)
    if next_random(ram, RNG) % DROP_ROLL < DROP_ODDS[kind]:
        drop_tooth(ram, x, y)


def wound(ram: bytearray, plan: FloorPlan, slot: int, damage: int) -> None:
    base = foe_base(slot)
    ram[base + FOE_HP] = max(0, ram[base + FOE_HP] - damage)
    ram[base + FOE_FLASH] = FLASH_FRAMES
    signal(ram, CHOMP)
    if not ram[base + FOE_HP]:
        kill(ram, slot)
        return
    if ram[base + FOE_KIND] == PEEPER:
        return
    hx, hy = hero_point(ram)
    x, y = foe_point(ram, slot)
    body = foe_body(ram, plan, slot)
    travel(ram, body, True, sign(x - hx) * FOE_KNOCK * SUBPIXELS)
    travel(ram, body, False, sign(y - hy) * FOE_KNOCK * SUBPIXELS)


def bite_damage(ram: bytearray) -> int:
    return FANG_DAMAGE if owns(ram, FANG) else 1


def bite_foes(ram: bytearray, plan: FloorPlan) -> None:
    point, radius = bite_point(ram), bite_reach(ram)[1]
    for slot in living(ram):
        if ram[BITE_HITS] >> slot & 1 or not within(point, foe_point(ram, slot), radius + FOE_HALF):
            continue
        ram[BITE_HITS] |= 1 << slot
        spark(ram, *point, SPARK, 0)
        wound(ram, plan, slot, bite_damage(ram))


def bite_pins(ram: bytearray) -> None:
    point, radius = bite_point(ram), bite_reach(ram)[1]
    for base in pin_bases():
        if ram[base] and within(point, pin_point(ram, base), radius):
            snap_pin(ram, base)


def resolve_bite(ram: bytearray, plan: FloorPlan) -> None:
    if not biting(ram):
        return
    bite_foes(ram, plan)
    bite_pins(ram)


def touch_foes(ram: bytearray) -> None:
    if shielded(ram):
        return
    hero = hero_point(ram)
    for slot in living(ram):
        x, y = foe_point(ram, slot)
        if awake(ram, slot) and abs(x - hero[0]) < CONTACT_REACH and abs(y - hero[1]) < CONTACT_REACH:
            hurt(ram, x, y)
            return
