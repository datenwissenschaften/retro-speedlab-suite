from dataclasses import dataclass
from functools import lru_cache
from operator import add

from retrospeedlab.games.deepset.chambers import CHAMBERS
from retrospeedlab.games.deepset.codes import HAZARDS
from retrospeedlab.games.deepset.grid import FOE_MARKS, HAZARD_MARK, MIRRORED, TILE_CODES, Depth, build_depth
from retrospeedlab.games.deepset.layout import CRUMBLED_BYTES, FOE_SLOTS, LANTERN_BYTES, PAVED_BYTES
from retrospeedlab.games.deepset.plans import BOSS_DEPTH, PLANS, DepthPlan
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

GENTLE = ("drift", "stairs", "basin", "basin side", "column", "zigzag", "funnel", "slalom")
TRICKY = ("underhang", "trench", "well", "crumble floor", "crumble stack")
FIERCE = ("gallery", "crumble pit")
TRICKY_FROM, FIERCE_FROM = 2, 5
FIRST_CHAMBERS = 8
RAMP_CAP = 16
THEME_EVERY = 2
ENTRANCE, EXIT = "mouth", "gate"
RANDOM_RANGE = 256
STATE = 0
STATE_SIZE = 2
CACHED_LEVELS = 16
BITS = 8
HAZARD_MARKS = frozenset({HAZARD_MARK, *(mark for mark, code in TILE_CODES.items() if code in HAZARDS)})
CRUMBLE_MARK, LANTERN_MARK = "%", "L"
LIMITS = (FOE_SLOTS, PAVED_BYTES * BITS, CRUMBLED_BYTES * BITS, LANTERN_BYTES * BITS)

Load = tuple[int, ...]


@dataclass(slots=True, frozen=True)
class EndlessLevel:
    theme: int
    depth: Depth


def chamber_load(name: str) -> Load:
    marks = "".join(CHAMBERS[name])
    return (
        sum(mark in FOE_MARKS for mark in marks),
        sum(mark in HAZARD_MARKS for mark in marks),
        marks.count(CRUMBLE_MARK),
        marks.count(LANTERN_MARK),
    )


LOADS = {name: chamber_load(name) for name in GENTLE + TRICKY + FIERCE}


def roll(state: bytearray, count: int) -> int:
    return next_random(state, STATE) * count // RANDOM_RANGE


def chamber_pool(ramp: int) -> tuple[str, ...]:
    return GENTLE + (TRICKY if ramp >= TRICKY_FROM else ()) + (FIERCE if ramp >= FIERCE_FROM else ())


def fits(used: Load, name: str) -> bool:
    return all(have + more <= limit for have, more, limit in zip(used, LOADS[name], LIMITS, strict=True))


def pick_chambers(state: bytearray, pool: tuple[str, ...], count: int) -> tuple[str, ...]:
    picked: list[str] = []
    used: Load = (0, 0, 0, 0)
    for _ in range(count):
        fitting = [name for name in pool if fits(used, name)]
        if not fitting:
            break
        name = fitting[roll(state, len(fitting))]
        used = tuple(map(add, used, LOADS[name]))
        picked.append(name + MIRRORED if roll(state, 2) else name)
    return tuple(picked)


@lru_cache(maxsize=CACHED_LEVELS)
def endless_level(seed: int, number: int) -> EndlessLevel:
    state = bytearray(STATE_SIZE)
    set_word(state, STATE, level_seed(seed, number))
    ramp = min(number, RAMP_CAP)
    theme = roll(state, min(BOSS_DEPTH, 1 + ramp // THEME_EVERY))
    chambers = pick_chambers(state, chamber_pool(ramp), FIRST_CHAMBERS + ramp)
    base = PLANS[theme]
    plan = DepthPlan(base.name, base.hint, base.hazard, base.air, base.ground, (ENTRANCE, *chambers, EXIT))
    return EndlessLevel(theme, build_depth(plan))
