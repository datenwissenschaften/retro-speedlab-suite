from functools import lru_cache

from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.sluicewell.locks import Lock
from retrospeedlab.games.sluicewell.tuning import COLUMNS, NOTCHES_PER_ROW

FIRST_QUOTA, QUOTA_CAP = 6, 12
FIRST_GRAVITY, GRAVITY_CAP, GRAVITY_STEP = 36, 12, 2
FIRST_RISE, RISE_CAP, LEVELS_PER_RISE = 1, 3, 4
DEBRIS_CAP, LEVELS_PER_DEBRIS = 6, 2
SURGE_FROM, FIRST_SURGE, SURGE_CAP, LEVELS_PER_SURGE = 4, 9, 5, 2
WATER_CAP_ROWS = 3
CAPPED_FROM = (QUOTA_CAP - FIRST_QUOTA) * 2
LEVEL_CACHE = 64
STATE = 0
WORD_BYTES = 2
SEED_SALT = 0x51CE
FIRST_WORDS = ("MILL", "REED", "OTTER", "FLINT", "MOSS", "CRANE", "WILLOW", "HERON", "ALDER", "PIKE")
LAST_WORDS = ("RACE", "GATE", "CUT", "WEIR", "REACH", "BASIN", "STEPS", "DROP")
NAME_LIMIT = 10
NAMES = tuple(name for first in FIRST_WORDS for last in LAST_WORDS if len(name := f"{first} {last}") <= NAME_LIMIT)


def quota(number: int) -> int:
    return min(QUOTA_CAP, FIRST_QUOTA + number // 2)


def gravity(number: int) -> int:
    return max(GRAVITY_CAP, FIRST_GRAVITY - number * GRAVITY_STEP)


def rise(number: int) -> int:
    return min(RISE_CAP, FIRST_RISE + number // LEVELS_PER_RISE)


def debris_rows(number: int) -> int:
    return min(DEBRIS_CAP, number // LEVELS_PER_DEBRIS)


def surge(number: int) -> int:
    if number < SURGE_FROM:
        return 0
    return max(SURGE_CAP, FIRST_SURGE - (number - SURGE_FROM) // LEVELS_PER_SURGE)


def skyline(state: bytearray, rows: int) -> tuple[int, ...]:
    channel = next_random(state, STATE) % COLUMNS
    return tuple(0 if x == channel else max(0, rows - next_random(state, STATE) % 3) for x in range(COLUMNS))


def debris(tops: tuple[int, ...], rows: int) -> tuple[str, ...]:
    return tuple("".join("#" if top >= rows - offset else "." for top in tops) for offset in range(rows))


def lock_name(state: bytearray) -> str:
    return NAMES[next_random(state, STATE) % len(NAMES)]


@lru_cache(maxsize=LEVEL_CACHE)
def endless_lock(seed: int, number: int) -> Lock:
    state = bytearray(WORD_BYTES)
    set_word(state, STATE, level_seed(seed, number))
    rows = debris_rows(number)
    tops = skyline(state, rows)
    water = min(WATER_CAP_ROWS, number // LEVELS_PER_RISE) * NOTCHES_PER_ROW
    name = lock_name(state)
    stones = word(state, STATE) ^ SEED_SALT
    return Lock(name, quota(number), gravity(number), rise(number), water, surge(number), stones, debris(tops, rows))
