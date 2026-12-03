from functools import lru_cache

from retrospeedlab.games.comet_courier.chunks import CHUNKS, GEM_TILE, ROAD_STAGES, Chunk
from retrospeedlab.games.comet_courier.layout import ENEMY_SLOTS, FLAG_BYTES
from retrospeedlab.games.comet_courier.maps import Segment, StageMap
from retrospeedlab.games.comet_courier.stages import Stage, parsed
from retrospeedlab.games.comet_courier.tuning import ROWS
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

DIFFICULTY_CAP = 8
FIRST_CHUNKS = 3
TIER_SPAN = 2
GEM_ODDS = 8
FLAG_LIMIT = FLAG_BYTES * 8
MARKER_ROW = ROWS - 3
CACHED_LEVELS = 4
START_PAD = ("....",) * MARKER_ROW + (".P..",) + ("####",) * 2
GOAL_PAD = ("............",) * MARKER_ROW + ("......M.....",) + ("############",) * 2


class Roll:
    def __init__(self, seed: int) -> None:
        self.state = bytearray(2)
        set_word(self.state, 0, seed)

    def below(self, limit: int) -> int:
        return next_random(self.state, 0) % limit


def chunk_count(difficulty: int) -> int:
    return FIRST_CHUNKS + difficulty // TIER_SPAN


def tiers(difficulty: int) -> range:
    ceiling = min(len(ROAD_STAGES) - 1, difficulty // TIER_SPAN)
    return range(max(0, ceiling - TIER_SPAN), ceiling + 1)


def thinned(chunk: Chunk, roll: Roll, keep: int, budget: int) -> tuple[Segment, int]:
    rows: list[str] = []
    for line in chunk.rows:
        kept: list[str] = []
        for char in line:
            if char == GEM_TILE:
                char = GEM_TILE if budget and roll.below(GEM_ODDS) < keep else "."
                budget -= char == GEM_TILE
            kept.append(char)
        rows.append("".join(kept))
    return tuple(rows), budget


def marked(rows: Segment, marker: str) -> Segment:
    return tuple(marker + line[1:] if row == MARKER_ROW else line for row, line in enumerate(rows))


def picked(roll: Roll, difficulty: int) -> list[Chunk]:
    chosen: list[Chunk] = []
    foes, rocks = ENEMY_SLOTS, FLAG_LIMIT
    for _ in range(chunk_count(difficulty)):
        fitting = [
            chunk
            for chunk in CHUNKS
            if chunk.tier in tiers(difficulty) and chunk.foes <= foes and chunk.rocks <= rocks and chunk not in chosen
        ]
        if not fitting:
            break
        chunk = fitting[roll.below(len(fitting))]
        foes, rocks = foes - chunk.foes, rocks - chunk.rocks
        chosen.append(chunk)
    return chosen


def road(roll: Roll, difficulty: int) -> list[Segment]:
    chosen = picked(roll, difficulty)
    keep, budget = GEM_ODDS - difficulty // TIER_SPAN, FLAG_LIMIT
    segments: list[Segment] = []
    for index, chunk in enumerate(chosen):
        rows, budget = thinned(chunk, roll, keep, budget)
        segments.append(marked(rows, "C") if index == len(chosen) // 2 else rows)
    return segments


@lru_cache(maxsize=CACHED_LEVELS)
def endless_stage(seed: int, number: int) -> Stage:
    roll = Roll(level_seed(seed, number))
    theme = roll.below(len(ROAD_STAGES))
    segments = (START_PAD, *road(roll, min(number, DIFFICULTY_CAP)), GOAL_PAD)
    return parsed(StageMap(f"DELIVERY {number + 1}", f"VIA {ROAD_STAGES[theme].name}", theme, segments))
