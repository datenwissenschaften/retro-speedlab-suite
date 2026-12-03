from functools import lru_cache

from retrospeedlab.games.sumspire.climb import climb_design
from retrospeedlab.games.sumspire.crash import crash_design
from retrospeedlab.games.sumspire.dice import dice_for
from retrospeedlab.games.sumspire.floors import Tower, parsed_floor
from retrospeedlab.games.sumspire.ramp import crash_level, ramp_for
from retrospeedlab.games.sumspire.themes import THEMES

ENDLESS_NAME = "ENDLESS"
CACHED_LEVELS = 8


@lru_cache(maxsize=CACHED_LEVELS)
def endless_tower(seed: int, number: int) -> Tower:
    dice, ramp = dice_for(seed, number), ramp_for(number)
    design = crash_design(dice, ramp) if crash_level(number) else climb_design(dice, ramp)
    floor = parsed_floor(design.plan, f"Endless level {number + 1}")
    return Tower(ENDLESS_NAME, design.tagline, number % len(THEMES), design.start_power, design.growth, (floor,))
