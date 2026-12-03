from functools import lru_cache

from retrospeedlab.games.caromfist.codes import BALLAST, CRATE
from retrospeedlab.games.caromfist.districts import Lock
from retrospeedlab.games.caromfist.tuning import BELT_BOTTOM, BELT_TOP
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

FIRST_CREW, CREW_CAP, LOCKS_PER_FOE = 2, 9, 2
FIRST_ACTIVE, ACTIVE_CAP, LOCKS_PER_ACTIVE = 2, 4, 4
HOOK_CHANCE_STEP, HOOK_CHANCE_CAP = 12, 96
CLACK_CHANCE = 72
CARGO_FROM, CARGO_CAP, LOCKS_PER_CARGO = 1, 3, 4
CAPPED_FROM = 16
CHANCE_RANGE = 256
LEVEL_CACHE = 64
STATE = 0
WORD_BYTES = 2
CARGO_LANES = (72, 128, 184)
CARGO_DEPTH_STEP = 12
CARGO_DEPTHS = tuple(range(BELT_TOP + 12, BELT_BOTTOM - 6, CARGO_DEPTH_STEP))


def crew_size(number: int) -> int:
    return min(CREW_CAP, FIRST_CREW + number // LOCKS_PER_FOE)


def active_cap(number: int) -> int:
    return min(ACTIVE_CAP, FIRST_ACTIVE + number // LOCKS_PER_ACTIVE)


def hook_chance(number: int) -> int:
    return min(HOOK_CHANCE_CAP, number * HOOK_CHANCE_STEP)


def cargo_count(number: int) -> int:
    return 0 if number < CARGO_FROM else min(CARGO_CAP, 1 + (number - CARGO_FROM) // LOCKS_PER_CARGO)


def roll(state: bytearray) -> int:
    return next_random(state, STATE)


def crew_letter(state: bytearray, number: int) -> str:
    if roll(state) < hook_chance(number):
        return "H"
    return "C" if roll(state) < CLACK_CHANCE else "D"


def cargo_piece(state: bytearray, lane: int) -> tuple[int, int, int]:
    kind = CRATE if roll(state) % 2 else BALLAST
    return kind, lane, CARGO_DEPTHS[roll(state) % len(CARGO_DEPTHS)]


@lru_cache(maxsize=LEVEL_CACHE)
def endless_lock(seed: int, number: int) -> Lock:
    state = bytearray(WORD_BYTES)
    set_word(state, STATE, level_seed(seed, number))
    crew = "".join(crew_letter(state, number) for _ in range(crew_size(number)))
    lanes = CARGO_LANES[roll(state) % len(CARGO_LANES) :] + CARGO_LANES
    cargo = tuple(cargo_piece(state, lane) for lane in sorted(set(lanes[: cargo_count(number)])))
    return Lock(crew, active_cap(number), cargo)
