from retrospeedlab.games.embercairn.codes import BANK, BANKED, GLINT, LURE, PICKUP, POCKETS
from retrospeedlab.games.embercairn.effects import burst, popup, spark
from retrospeedlab.games.embercairn.layout import (
    BANKED as BANKED_AT,
)
from retrospeedlab.games.embercairn.layout import (
    CARRIED,
    EMBER_LIFE,
    EMBER_SIZE,
    EMBER_SLOTS,
    EMBER_VALUE,
    EMBER_X,
    EMBER_Y,
    EMBERS,
    MAX_WARMTH,
    TOTAL,
    UPGRADES,
    WARMTH,
)
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.embercairn.tuning import (
    ARENA_HEIGHT,
    BASE_CARRY,
    BASE_MAGNET,
    COUNT_LIMIT,
    EDGE,
    EMBER_FRAMES,
    HEARTH_REACH,
    LURE_STEP,
    MAGNET_SPEED,
    PICK_REACH,
    POCKET_STEP,
)
from retrospeedlab.games.shared.ram import Memory, set_word, word

EMBERS_END = EMBERS + EMBER_SLOTS * EMBER_SIZE
SPILL_LUMPS = ((-14, -6), (14, -6), (-8, 12), (8, 12))
BYTE = 0xFF
BANK_SPREAD = 10


def carry_cap(ram: Memory) -> int:
    return BASE_CARRY + POCKET_STEP * ram[UPGRADES + POCKETS]


def magnet(ram: Memory) -> int:
    return BASE_MAGNET + LURE_STEP * ram[UPGRADES + LURE]


def ember_bases() -> range:
    return range(EMBERS, EMBERS_END, EMBER_SIZE)


def drop(ram: bytearray, x: int, y: int, value: int) -> None:
    lives = [ram[base + EMBER_LIFE] for base in ember_bases()]
    base = EMBERS + lives.index(min(lives)) * EMBER_SIZE
    ram[base + EMBER_LIFE] = EMBER_FRAMES
    ram[base + EMBER_X] = max(EDGE, min(BYTE - EDGE, x))
    ram[base + EMBER_Y] = max(EDGE, min(ARENA_HEIGHT - EDGE, y))
    ram[base + EMBER_VALUE] = min(BYTE, value)


def spill(ram: bytearray, x: int, y: int) -> None:
    lost = (ram[CARRIED] + 1) // 2
    ram[CARRIED] -= lost
    for index, (dx, dy) in enumerate(SPILL_LUMPS):
        share = lost // len(SPILL_LUMPS) + (index < lost % len(SPILL_LUMPS))
        if share:
            drop(ram, x + dx, y + dy, share)


def pull(ram: bytearray, base: int, hx: int, hy: int) -> None:
    for axis, target in ((EMBER_X, hx), (EMBER_Y, hy)):
        gap = target - ram[base + axis]
        ram[base + axis] += max(-MAGNET_SPEED, min(MAGNET_SPEED, gap))


def gather(ram: bytearray, hero: tuple[int, int], ticking: bool) -> int:
    hx, hy = hero
    room, reach, events = carry_cap(ram) - ram[CARRIED], magnet(ram), 0
    for base in ember_bases():
        if not ram[base + EMBER_LIFE]:
            continue
        ram[base + EMBER_LIFE] -= ticking
        gap = max(abs(ram[base + EMBER_X] - hx), abs(ram[base + EMBER_Y] - hy))
        if room <= 0 or gap > reach:
            continue
        if gap > PICK_REACH:
            pull(ram, base, hx, hy)
            continue
        taken = min(room, ram[base + EMBER_VALUE])
        ram[CARRIED] += taken
        ram[base + EMBER_VALUE] -= taken
        room -= taken
        if not ram[base + EMBER_VALUE]:
            ram[base + EMBER_LIFE] = 0
        spark(ram, ram[base + EMBER_X], ram[base + EMBER_Y], GLINT, 0)
        events |= PICKUP
    return events


def bank(ram: bytearray, plan: NightPlan, hero: tuple[int, int]) -> int:
    x, y = plan.hearth
    if not ram[CARRIED] or max(abs(hero[0] - x), abs(hero[1] - y)) > HEARTH_REACH:
        return 0
    amount, ram[CARRIED] = ram[CARRIED], 0
    set_word(ram, BANKED_AT, min(COUNT_LIMIT, word(ram, BANKED_AT) + amount))
    set_word(ram, TOTAL, min(COUNT_LIMIT, word(ram, TOTAL) + amount))
    ram[WARMTH] = min(ram[MAX_WARMTH], ram[WARMTH] + 1)
    popup(ram, x, y - 16, BANKED, amount)
    burst(ram, x, y - 4, GLINT, BANK_SPREAD)
    return BANK


def clear_embers(ram: bytearray) -> None:
    ram[EMBERS:EMBERS_END] = bytes(EMBERS_END - EMBERS)
