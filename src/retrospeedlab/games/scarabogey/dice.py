from collections.abc import Sequence
from dataclasses import dataclass

from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

STATE = 0
STATE_SIZE = 2
ROLL_RANGE = 256


@dataclass(slots=True)
class Dice:
    state: bytearray

    def roll(self, count: int) -> int:
        return next_random(self.state, STATE) % count

    def between(self, low: int, high: int) -> int:
        if high < low:
            raise ValueError(f"Cannot roll between {low} and {high}")
        return low + next_random(self.state, STATE) * (high - low + 1) // ROLL_RANGE

    def pick[T](self, items: Sequence[T]) -> T:
        return items[self.roll(len(items))]


def dice_for(seed: int, number: int) -> Dice:
    state = bytearray(STATE_SIZE)
    set_word(state, STATE, level_seed(seed, number))
    return Dice(state)
