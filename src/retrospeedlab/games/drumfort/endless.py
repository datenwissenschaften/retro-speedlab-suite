from functools import cache

from retrospeedlab.games.drumfort.grid import LANES
from retrospeedlab.games.drumfort.layout import ENDLESS, ENDLESS_CLEARS, ENDLESS_SEED, FOE_SLOTS
from retrospeedlab.games.drumfort.stages import ALL_CARDS, STAGES, Stage
from retrospeedlab.games.drumfort.themes import THEMES
from retrospeedlab.games.drumfort.waves import Spawn, Wave
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import Memory, set_word, word

SOURCES = STAGES[:-1]
WAVE_COUNT = 5
LEVELS_PER_TIER = 2
TOP_TIER = len(SOURCES) - 1
SQUEEZE_FROM = TOP_TIER * LEVELS_PER_TIER
FULL_PACE, PACE_STEP, PACE_FLOOR = 100, 3, 64
COGS_START, COGS_STEP, COGS_FLOOR = 500, 10, 400
REST_START, REST_STEP, REST_FLOOR = 600, 10, 480
FIRST_REST = 480
GAP_FLOOR = 12
DIFFICULTY_CAP = SQUEEZE_FROM + (FULL_PACE - PACE_FLOOR) // PACE_STEP


def endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARS)


def tier(number: int) -> int:
    return min(TOP_TIER, number // LEVELS_PER_TIER)


def pace(number: int) -> int:
    return max(PACE_FLOOR, FULL_PACE - PACE_STEP * max(0, number - SQUEEZE_FROM))


def ramped(start: int, step: int, floor: int, number: int) -> int:
    return max(floor, start - step * number)


def remapped(wave: Wave, mirror: bool, shift: int, number: int) -> Wave:
    return Wave(
        tuple(
            Spawn(
                spawn.kind,
                ((LANES - 1 - spawn.lane if mirror else spawn.lane) + shift) % LANES,
                max(GAP_FLOOR, spawn.gap * pace(number) // FULL_PACE),
            )
            for spawn in wave.spawns
        )
    )


def drawn_wave(state: bytearray, index: int, number: int) -> Wave:
    top = tier(number)
    low = max(0, top - 1)
    source = SOURCES[low + next_random(state, 0) % (top - low + 1)].waves[index]
    return remapped(source, bool(next_random(state, 0) & 1), next_random(state, 0) % LANES, number)


def fitted(waves: list[Wave]) -> tuple[Wave, ...]:
    overflow = max(0, sum(len(wave.spawns) for wave in waves) - FOE_SLOTS)
    last = waves[-1].spawns
    return (*waves[:-1], Wave(last[: len(last) - overflow]))


@cache
def endless_stage(seed: int, number: int) -> Stage:
    state = bytearray(2)
    set_word(state, 0, level_seed(seed, number))
    waves = fitted([drawn_wave(state, index, number) for index in range(WAVE_COUNT)])
    theme = number % len(THEMES)
    foes = sum(len(wave.spawns) for wave in waves)
    return Stage(
        STAGES[theme].name,
        f"{foes} rust in {len(waves)} waves",
        theme,
        ALL_CARDS,
        ramped(COGS_START, COGS_STEP, COGS_FLOOR, number),
        FIRST_REST,
        ramped(REST_START, REST_STEP, REST_FLOOR, number),
        waves,
    )


def current_stage(ram: Memory) -> Stage:
    return endless_stage(word(ram, ENDLESS_SEED), cleared(ram))
