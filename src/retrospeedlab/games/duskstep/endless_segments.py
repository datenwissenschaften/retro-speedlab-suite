from retrospeedlab.games.duskstep.segments import LIBRARY, NAMED
from retrospeedlab.games.duskstep.street import Segment, mirrored
from retrospeedlab.games.duskstep.tuning import CHECKPOINT_EVERY
from retrospeedlab.games.shared.endless import level_seed

TIER_EVERY = 3
TOP_TIER = max(each.tier for each in LIBRARY)
CAPPED_FROM = TOP_TIER * TIER_EVERY
FIRST = NAMED["stroll"]
MIRROR_BIT = 1 << 8


def tier(level: int) -> int:
    return min(TOP_TIER, level // TIER_EVERY)


def pool(level: int) -> tuple[Segment, ...]:
    top = tier(level)
    return tuple(each for each in LIBRARY if top - 1 <= each.tier <= top)


def endless_segment(seed: int, number: int) -> Segment:
    if number == 0:
        return FIRST
    roll = level_seed(seed, number)
    choices = pool(number // CHECKPOINT_EVERY)
    picked = choices[roll % len(choices)]
    return mirrored(picked) if roll & MIRROR_BIT else picked
