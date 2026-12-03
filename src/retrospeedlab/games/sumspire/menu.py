from dataclasses import dataclass

from retrospeedlab.games.sumspire.codes import HOPPER, SITTER
from retrospeedlab.games.sumspire.dice import Dice
from retrospeedlab.games.sumspire.ramp import Ramp, bite_below
from retrospeedlab.games.sumspire.sketch import TOP

LOCKABLE = (SITTER, HOPPER)


@dataclass(slots=True, frozen=True)
class Meal:
    storey: int
    kind: int
    locked: bool


def storeys_of(count: int) -> list[int]:
    return [index * TOP // count for index in range(count)]


def kind_of(dice: Dice, ramp: Ramp, locked: bool) -> int:
    return dice.pick([kind for kind in LOCKABLE if kind in ramp.kinds] if locked else ramp.kinds)


def menu(dice: Dice, ramp: Ramp) -> list[Meal]:
    storeys = storeys_of(ramp.climb_meals)
    lockable = [index for index in range(1, len(storeys)) if storeys[index - 1] == storeys[index]]
    locked = set(dice.shuffled(lockable)[: ramp.locked])
    return [Meal(storey, kind_of(dice, ramp, index in locked), index in locked) for index, storey in enumerate(storeys)]


def priced(dice: Dice, meals: list[Meal], power: int) -> list[int]:
    values: list[int] = []
    arrival, storey = power, -1
    for meal in meals:
        if meal.storey != storey:
            arrival, storey = power + sum(values), meal.storey
        top = power + sum(values) - 1
        values.append(dice.between(arrival, top) if meal.locked else bite_below(dice, arrival))
    return values
