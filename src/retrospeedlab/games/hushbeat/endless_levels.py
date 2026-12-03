from dataclasses import dataclass
from functools import lru_cache

from retrospeedlab.games.hushbeat.grid import Room
from retrospeedlab.games.hushbeat.mirror import FLIPS, mirrored
from retrospeedlab.games.hushbeat.world_map import BOSS_ROOM, FINAL_HEIST, ROOMS
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

FIRST_ROOMS = 2
MAX_ROOMS = 4
LEVELS_PER_ROOM = 3
HEIST_SPAN = 3
LEVELS_PER_HEIST = 2
TEMPO_CAP = 6
LEVELS_PER_TEMPO = 2
CAPPED_FROM = TEMPO_CAP * LEVELS_PER_TEMPO
LEVEL_CACHE = 64
STATE = 0
WORD_BYTES = 2


@dataclass(slots=True, frozen=True)
class Level:
    heists: tuple[int, ...]
    rooms: tuple[Room, ...]
    tempo: int


def room_count(number: int) -> int:
    return min(MAX_ROOMS, FIRST_ROOMS + number // LEVELS_PER_ROOM)


def hardest_heist(number: int) -> int:
    return min(FINAL_HEIST, 1 + number // LEVELS_PER_HEIST)


def start_tempo(number: int) -> int:
    return min(TEMPO_CAP, number // LEVELS_PER_TEMPO)


def room_pool(number: int) -> list[tuple[int, int]]:
    top = hardest_heist(number)
    return [
        (heist, index)
        for heist in range(max(0, top - HEIST_SPAN + 1), top + 1)
        for index in range(len(ROOMS[heist]))
        if (heist, index) != (FINAL_HEIST, BOSS_ROOM)
    ]


@lru_cache(maxsize=LEVEL_CACHE)
def endless_level(seed: int, number: int) -> Level:
    state = bytearray(WORD_BYTES)
    set_word(state, STATE, level_seed(seed, number))
    pool = room_pool(number)
    picks = [pool.pop(next_random(state, STATE) % len(pool)) for _ in range(room_count(number))]
    rooms = tuple(mirrored(heist, index, next_random(state, STATE) % FLIPS) for heist, index in picks)
    return Level(tuple(heist for heist, _ in picks), rooms, start_tempo(number))
