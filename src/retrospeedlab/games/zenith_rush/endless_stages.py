from dataclasses import dataclass
from functools import lru_cache

from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.zenith_rush.codes import DARTER, FENCE
from retrospeedlab.games.zenith_rush.formations import Spawn, Wave, schedule
from retrospeedlab.games.zenith_rush.stages import FINAL_LEVEL, STAGES, Stage
from retrospeedlab.games.zenith_rush.trig import TURN
from retrospeedlab.games.zenith_rush.tuning import FENCE_HALF_GAP, SCROLL_BASE, SHIP_HIT, SHIP_SPEED

CHUNK_LENGTH = 400
LEAD_IN = 40
FIRST_CHUNKS, MOST_CHUNKS, CHUNK_EVERY = 3, 7, 2
FIRST_GAP, GAP_STEP = 160, 16
TIER_EVERY = 2
DIFFICULTY_CAP = max(FINAL_LEVEL * TIER_EVERY, (MOST_CHUNKS - FIRST_CHUNKS) * CHUNK_EVERY, FIRST_GAP // GAP_STEP)
FIT_STEP = 20
BOSS_DISTANCE = 100
DENSITY_WINDOW = 200
SUB_PIXELS = 256
SCREEN_WIDTH = 256
MIRRORED_PHASE = TURN // 2
BYTE = 0xFF
CACHED_LEVELS = 64
SIDES_OF_A_COIN = 2


@dataclass(slots=True)
class Dice:
    state: bytearray

    def roll(self, sides: int) -> int:
        return next_random(self.state, 0) % sides


def dice_for(seed: int, number: int) -> Dice:
    state = bytearray(2)
    set_word(state, 0, level_seed(seed, number))
    return Dice(state)


def moved(spawn: Spawn, distance: int) -> Spawn:
    return Spawn(spawn.distance + distance, spawn.kind, spawn.x, spawn.param)


def mirrored(spawn: Spawn) -> Spawn:
    param = (spawn.param + MIRRORED_PHASE) & BYTE if spawn.kind == DARTER else spawn.param
    return Spawn(spawn.distance, spawn.kind, SCREEN_WIDTH - spawn.x, param)


def chunk_at(waves: Wave, start: int) -> Wave:
    return tuple(moved(spawn, -start) for spawn in waves if 0 <= spawn.distance - start < CHUNK_LENGTH)


def chunks_of(waves: Wave) -> tuple[Wave, ...]:
    cut = (chunk_at(waves, start) for start in range(0, waves[-1].distance + 1, CHUNK_LENGTH))
    return tuple(chunk for chunk in cut if chunk)


def densest(waves: Wave) -> int:
    distances = [spawn.distance for spawn in waves]
    first, most = 0, 0
    for last, distance in enumerate(distances):
        while distances[first] <= distance - DENSITY_WINDOW:
            first += 1
        most = max(most, last - first + 1)
    return most


def fence_reachable(first: Spawn, second: Spawn) -> bool:
    frames = (second.distance - first.distance) * SUB_PIXELS // SCROLL_BASE
    return abs(second.x - first.x) - 2 * (FENCE_HALF_GAP - SHIP_HIT) <= SHIP_SPEED * frames


def fences_fair(waves: Wave) -> bool:
    fences = [spawn for spawn in waves if spawn.kind == FENCE]
    return all(fence_reachable(first, second) for first, second in zip(fences, fences[1:]))


CHUNKS = tuple(chunks_of(stage.waves) for stage in STAGES)
DENSITY_CAP = max(densest(stage.waves) for stage in STAGES)


def fair(waves: Wave) -> bool:
    return densest(waves) <= DENSITY_CAP and fences_fair(waves)


def fitted(waves: Wave, chunk: Wave, start: int) -> Wave:
    while not fair(placed := schedule(waves, tuple(moved(spawn, start) for spawn in chunk))):
        start += FIT_STEP
    return placed


def drawn_chunk(dice: Dice, tier: int) -> Wave:
    pool = CHUNKS[dice.roll(tier + 1)]
    chunk = pool[dice.roll(len(pool))]
    return tuple(mirrored(spawn) for spawn in chunk) if dice.roll(SIDES_OF_A_COIN) else chunk


def ramp(number: int) -> tuple[int, int, int]:
    tier = min(FINAL_LEVEL, number // TIER_EVERY)
    chunks = min(MOST_CHUNKS, FIRST_CHUNKS + number // CHUNK_EVERY)
    return tier, chunks, max(0, FIRST_GAP - number * GAP_STEP)


@lru_cache(maxsize=CACHED_LEVELS)
def endless_stage(seed: int, number: int) -> Stage:
    dice = dice_for(seed, number)
    tier, chunks, gap = ramp(number)
    home = STAGES[dice.roll(tier + 1)]
    waves = fitted((), drawn_chunk(dice, tier), LEAD_IN)
    for _ in range(chunks - 1):
        waves = fitted(waves, drawn_chunk(dice, tier), waves[-1].distance + gap + 1)
    return Stage(home.name, home.motto, home.theme, waves[-1].distance + BOSS_DISTANCE, home.boss, waves)
