from dataclasses import dataclass

from retrospeedlab.games.sumspire.codes import FLIER, HOPPER, SITTER, WALKER
from retrospeedlab.games.sumspire.dice import Dice

RAMP_CAP = 16
CRASH_EVERY = 3
FIRST_MEALS, MORE_MEALS = 3, 5
FIRST_CRASH_MEALS, MORE_CRASH_MEALS = 2, 2
LOCK_EVERY = 5
SPIKE_EVERY, SPIKE_HEAD_START = 4, 2
WIDE_SPIKES = 10
FIRST_SLACK, SLACK_EVERY = 2, 6
BONUS_EVERY = 8
SCALE_EVERY, SCALE_LIMIT, SCALE_BASE = 6, 2, 10
LOWEST_START, HIGHEST_START = 3, 9
SMALLEST_BITE = 3
KIND_STAGES = ((0, SITTER), (2, WALKER), (5, HOPPER), (8, FLIER))


@dataclass(slots=True, frozen=True)
class Ramp:
    stage: int

    @property
    def climb_meals(self) -> int:
        return FIRST_MEALS + self.stage * MORE_MEALS // RAMP_CAP

    @property
    def crash_meals(self) -> int:
        return FIRST_CRASH_MEALS + self.stage * MORE_CRASH_MEALS // RAMP_CAP

    @property
    def bonus_meals(self) -> int:
        return 1 + self.stage // BONUS_EVERY

    @property
    def locked(self) -> int:
        return self.stage // LOCK_EVERY

    @property
    def spikes(self) -> int:
        return (self.stage + SPIKE_HEAD_START) // SPIKE_EVERY

    @property
    def spike_width(self) -> int:
        return 1 + int(self.stage >= WIDE_SPIKES)

    @property
    def slack(self) -> int:
        return max(0, FIRST_SLACK - self.stage // SLACK_EVERY)

    @property
    def kinds(self) -> tuple[int, ...]:
        return tuple(kind for first, kind in KIND_STAGES if self.stage >= first)

    def start_power(self, dice: Dice) -> int:
        return dice.between(LOWEST_START, HIGHEST_START) * SCALE_BASE ** min(self.stage // SCALE_EVERY, SCALE_LIMIT)


def ramp_for(number: int) -> Ramp:
    return Ramp(min(number, RAMP_CAP))


def crash_level(number: int) -> bool:
    return number % CRASH_EVERY == CRASH_EVERY - 1


def bite_below(dice: Dice, power: int) -> int:
    return dice.between(max(1, power // SMALLEST_BITE), power - 1)
