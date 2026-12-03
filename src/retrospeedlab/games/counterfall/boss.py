from retrospeedlab.games.counterfall.codes import BOSS_HIT, BOSS_ROAR, CHIME, DUST, FINALE, MUSIC, SHARD, SLAM, SPARK
from retrospeedlab.games.counterfall.cogs import clear_cogs, update_cogs
from retrospeedlab.games.counterfall.effects import burst, shake, signal
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.hazards import kill
from retrospeedlab.games.counterfall.layout import (
    BOSS_DIRECTION,
    BOSS_FLASH,
    BOSS_HOME_Y,
    BOSS_HP,
    BOSS_TIMER,
    BOSS_X,
    BOSS_Y,
    MODE,
    MODE_TIMER,
    WEIGHT_PRESENT,
    WEIGHT_SIZE,
    WEIGHT_TIMER,
    WEIGHT_VY,
    WEIGHT_Y,
    WEIGHTS,
)
from retrospeedlab.games.counterfall.solids import hero_box, overlaps
from retrospeedlab.games.counterfall.splits import record_split
from retrospeedlab.games.counterfall.tuning import BALLAST, FINALE_FRAMES, ROOM_WIDTH, SUBPIXELS
from retrospeedlab.games.counterfall.world_map import in_boss_room
from retrospeedlab.games.shared.ram import Memory, set_word, word

MAX_HP = 6
BOSS_WIDTH, BOSS_HEIGHT = 40, 28
BOSS_START_X = 108
BOSS_TOP = 94
BOSS_MARGIN = 16
BASE_SPEED = 16
SPEED_PER_HIT = 6
BOB_PERIOD = 128
BOB_BASE = 6
BOB_PER_HIT = 8
BITE_INSET = 4
FLASH_FRAMES = 24
HIT_SHAKE = 18
RESPAWN_FRAMES = 150
HIT_SHARDS = 8
GUARD_FRAMES = 80
CLANG_SHAKE = 6


def wake_boss(ram: bytearray) -> None:
    set_word(ram, BOSS_X, BOSS_START_X * SUBPIXELS)
    ram[BOSS_HP], ram[BOSS_TIMER], ram[BOSS_FLASH], ram[BOSS_DIRECTION] = MAX_HP, 0, 0, 0
    ram[BOSS_HOME_Y], ram[BOSS_Y] = BOSS_TOP, BOSS_TOP
    clear_cogs(ram)
    signal(ram, BOSS_ROAR)


def hits_taken(ram: Memory) -> int:
    return MAX_HP - ram[BOSS_HP]


def boss_box(ram: Memory) -> tuple[int, int, int, int]:
    return word(ram, BOSS_X) // SUBPIXELS, ram[BOSS_Y], BOSS_WIDTH, BOSS_HEIGHT


def boss_center(ram: Memory) -> tuple[int, int]:
    x, y, width, height = boss_box(ram)
    return x + width // 2, y + height // 2


def bob(ram: Memory) -> int:
    phase = ram[BOSS_TIMER] % BOB_PERIOD
    quarter = BOB_PERIOD // 4
    wave = phase if phase < quarter else 2 * quarter - phase if phase < 3 * quarter else phase - BOB_PERIOD
    return wave * (BOB_BASE + BOB_PER_HIT * hits_taken(ram)) // quarter


def patrol(ram: bytearray) -> None:
    speed = BASE_SPEED + SPEED_PER_HIT * hits_taken(ram)
    x = word(ram, BOSS_X) + (-speed if ram[BOSS_DIRECTION] else speed)
    low, high = BOSS_MARGIN * SUBPIXELS, (ROOM_WIDTH - BOSS_MARGIN - BOSS_WIDTH) * SUBPIXELS
    if x <= low or x >= high:
        ram[BOSS_DIRECTION] ^= 1
    set_word(ram, BOSS_X, max(low, min(high, x)))
    ram[BOSS_TIMER] = (ram[BOSS_TIMER] + 1) % BOB_PERIOD
    ram[BOSS_Y] = ram[BOSS_HOME_Y] + bob(ram)


def bitten(ram: Memory) -> bool:
    x, y, width, height = boss_box(ram)
    jaws = (x + BITE_INSET, y + BITE_INSET, width - 2 * BITE_INSET, height - 2 * BITE_INSET)
    return overlaps(hero_box(ram), jaws)


def guarded(ram: Memory) -> bool:
    return ram[BOSS_TIMER] < GUARD_FRAMES


def strikes(ram: Memory, left: int, top: int) -> bool:
    return in_boss_room(ram) and bool(ram[BOSS_HP]) and overlaps((left, top, BALLAST, BALLAST), boss_box(ram))


def clang(ram: bytearray, left: int, top: int) -> None:
    burst(ram, (left + BALLAST // 2, top + BALLAST // 2), DUST, HIT_SHARDS, 8)
    shake(ram, CLANG_SHAKE)
    signal(ram, SLAM)


def strike(ram: bytearray, slot: int, left: int, top: int) -> None:
    base = WEIGHTS + slot * WEIGHT_SIZE
    ram[base + WEIGHT_PRESENT], ram[base + WEIGHT_TIMER] = 0, RESPAWN_FRAMES
    if guarded(ram):
        clang(ram, left, top)
        return
    ram[BOSS_HP] -= 1
    ram[BOSS_FLASH] = FLASH_FRAMES
    burst(ram, (left + BALLAST // 2, top + BALLAST // 2), SHARD, HIT_SHARDS, 10)
    burst(ram, boss_center(ram), SPARK, HIT_SHARDS, 12)
    shake(ram, HIT_SHAKE)
    signal(ram, BOSS_HIT)
    if not ram[BOSS_HP]:
        record_split(ram)
        clear_cogs(ram)
        ram[MODE], ram[MODE_TIMER] = FINALE, FINALE_FRAMES
        signal(ram, MUSIC)


def restock(ram: bytearray, room: Room) -> None:
    for slot, (left, top) in enumerate(room.ballast):
        base = WEIGHTS + slot * WEIGHT_SIZE
        if ram[base + WEIGHT_PRESENT]:
            continue
        ram[base + WEIGHT_TIMER] = max(0, ram[base + WEIGHT_TIMER] - 1)
        if ram[base + WEIGHT_TIMER] or overlaps((left, top, BALLAST, BALLAST), hero_box(ram)):
            continue
        ram[base + WEIGHT_PRESENT] = 1
        set_word(ram, base + WEIGHT_Y, top * SUBPIXELS)
        set_word(ram, base + WEIGHT_VY, 0)
        burst(ram, (left + BALLAST // 2, top + BALLAST // 2), CHIME, 6, 6)


def update_boss(ram: bytearray, room: Room) -> None:
    ram[BOSS_FLASH] = max(0, ram[BOSS_FLASH] - 1)
    if not ram[BOSS_HP]:
        return
    patrol(ram)
    restock(ram, room)
    if guarded(ram):
        update_cogs(ram, boss_center(ram)[0])
    if bitten(ram):
        kill(ram)
