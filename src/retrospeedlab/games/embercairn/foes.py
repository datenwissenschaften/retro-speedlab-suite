from retrospeedlab.games.embercairn.codes import BURN, CINDER, DROWSE, KILL, LURCHER, SMOKE, SMUDGE
from retrospeedlab.games.embercairn.effects import burst, spark
from retrospeedlab.games.embercairn.embers import drop
from retrospeedlab.games.embercairn.harm import hurt, shielded
from retrospeedlab.games.embercairn.layout import (
    FOE_DIR,
    FOE_FLASH,
    FOE_HP,
    FOE_KIND,
    FOE_SIZE,
    FOE_SLOTS,
    FOE_TIMER,
    FOE_X,
    FOE_Y,
    FOES,
    KILLS,
)
from retrospeedlab.games.embercairn.motion import DIRECTIONS, heading, point_at, put, scaled, settle, shove, sign
from retrospeedlab.games.embercairn.ring import Ring, scorched
from retrospeedlab.games.embercairn.tuning import CONTACT_REACH, COUNT_LIMIT, DROWSE_REACH, FLAME_REACH, SUBPIXELS
from retrospeedlab.games.embercairn.tuning import FOE_FLASH as FLASH_FRAMES
from retrospeedlab.games.shared.ram import Memory, set_word, word

HEALTH = {SMUDGE: 1, LURCHER: 2, DROWSE: 5}
SPEED = {SMUDGE: 8, LURCHER: 5, DROWSE: 6}
DROPS = {SMUDGE: 1, LURCHER: 2, DROWSE: 3}
REACH = {SMUDGE: CONTACT_REACH, LURCHER: CONTACT_REACH, DROWSE: DROWSE_REACH}
LEAPING = 1 << 3
AIM_BITS = LEAPING - 1
LEAP_FRAMES = 14
LEAP_SPEED = 30
REST_FRAMES = 50
SPREAD = ((0, 0), (7, 0), (-7, 0), (0, 7), (0, -7), (5, 5), (-5, 5), (5, -5), (-5, -5))
FOES_END = FOES + FOE_SLOTS * FOE_SIZE
KILL_SPREAD = 5
SPACE = 9
PART_SPEED = 16


def foe_bases() -> range:
    return range(FOES, FOES_END, FOE_SIZE)


def living(ram: Memory) -> int:
    return sum(1 for base in foe_bases() if ram[base])


def spawn_foe(ram: bytearray, kind: int, x: int, y: int) -> bool:
    base = next((base for base in foe_bases() if not ram[base]), None)
    if base is None:
        return False
    ram[base : base + FOE_SIZE] = bytes(FOE_SIZE)
    ram[base + FOE_KIND], ram[base + FOE_HP], ram[base + FOE_TIMER] = kind, HEALTH[kind], REST_FRAMES
    put(ram, base + FOE_X, x, y)
    spark(ram, x, y, SMOKE, 0)
    return True


def clear_foes(ram: bytearray) -> None:
    for base in foe_bases():
        if ram[base]:
            x, y = point_at(ram, base + FOE_X)
            spark(ram, x, y, SMOKE, 0)
    ram[FOES:FOES_END] = bytes(FOES_END - FOES)


def lurch(ram: bytearray, base: int, dx: int, dy: int, haste: int) -> tuple[int, int]:
    ram[base + FOE_TIMER] = max(0, ram[base + FOE_TIMER] - 1)
    leaping = ram[base + FOE_DIR] & LEAPING
    if not leaping and not ram[base + FOE_TIMER]:
        ram[base + FOE_DIR], ram[base + FOE_TIMER] = heading(dx, dy) | LEAPING, LEAP_FRAMES
        return 0, 0
    if leaping and not ram[base + FOE_TIMER]:
        ram[base + FOE_DIR], ram[base + FOE_TIMER] = 0, REST_FRAMES
        return 0, 0
    if leaping:
        return scaled(*DIRECTIONS[ram[base + FOE_DIR] & AIM_BITS], LEAP_SPEED + haste)
    return scaled(sign(dx), sign(dy), SPEED[LURCHER] + haste)


def stalk(ram: bytearray, base: int, slot: int, hero: tuple[int, int], haste: int) -> tuple[int, int]:
    sub_x, sub_y = word(ram, base + FOE_X), word(ram, base + FOE_Y)
    ox, oy = SPREAD[slot % len(SPREAD)]
    dx, dy = hero[0] + ox - sub_x // SUBPIXELS, hero[1] + oy - sub_y // SUBPIXELS
    kind = ram[base + FOE_KIND]
    if kind == LURCHER:
        vx, vy = lurch(ram, base, dx, dy, haste)
    else:
        vx, vy = scaled(sign(dx), sign(dy), SPEED[kind] + haste)
    return settle(ram, base + FOE_X, sub_x + vx, sub_y + vy)


def kill(ram: bytearray, base: int, x: int, y: int) -> int:
    drop(ram, x, y, DROPS[ram[base + FOE_KIND]])
    burst(ram, x, y, CINDER, KILL_SPREAD)
    ram[base : base + FOE_SIZE] = bytes(FOE_SIZE)
    set_word(ram, KILLS, min(COUNT_LIMIT, word(ram, KILLS) + 1))
    return KILL


def burn(ram: bytearray, base: int, x: int, y: int, damage: int) -> int:
    ram[base + FOE_HP] = max(0, ram[base + FOE_HP] - damage)
    if not ram[base + FOE_HP]:
        return kill(ram, base, x, y)
    ram[base + FOE_FLASH] = FLASH_FRAMES
    spark(ram, x, y, CINDER, 0)
    return BURN


def part(ram: bytearray, base: int, point: tuple[int, int], other: tuple[int, int]) -> tuple[int, int]:
    if abs(point[0] - other[0]) >= SPACE or abs(point[1] - other[1]) >= SPACE:
        return point
    dx, dy = sign(point[0] - other[0]) or 1, sign(point[1] - other[1])
    shove(ram, base + FOE_X, dx * PART_SPEED, dy * PART_SPEED)
    return point_at(ram, base + FOE_X)


def update_foes(ram: bytearray, hero: tuple[int, int], ring: Ring | None, haste: int) -> int:
    events, other = 0, (-SPACE, -SPACE)
    for slot, base in enumerate(foe_bases()):
        kind = ram[base]
        if not kind:
            continue
        x, y = other = part(ram, base, stalk(ram, base, slot, hero, haste), other)
        if ram[base + FOE_FLASH]:
            ram[base + FOE_FLASH] -= 1
        elif ring is not None and scorched(ring, x, y, FLAME_REACH):
            events |= burn(ram, base, x, y, ring.damage)
            if not ram[base]:
                continue
        reach = REACH[kind]
        if abs(x - hero[0]) < reach and abs(y - hero[1]) < reach and not shielded(ram):
            hurt(ram, x, y)
    return events
