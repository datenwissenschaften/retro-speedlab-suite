from retrospeedlab.games.sumspire.codes import SITTER, WALKER, WARDEN
from retrospeedlab.games.sumspire.dice import Dice
from retrospeedlab.games.sumspire.ramp import Ramp, bite_below
from retrospeedlab.games.sumspire.sketch import (
    DOOR,
    INTERIOR,
    PLATFORM_ROWS,
    START,
    STOREY_ROWS,
    TOP,
    WALL,
    Design,
    Sketch,
    blank_sketch,
)

CRUMBLE = "x"
PATCH = 3
FAR_PATCH, NEAR_PATCH, PATCH_SHIFT = 11, 1, 2
TOP_MEALS_FROM, BONUS_FROM, MEALS_TO, MEAL_SPACING = 3, 5, 11, 2
DOOR_COLUMN, WARDEN_COLUMN = 1, 3
CRASH_KINDS = (SITTER, WALKER)
TAGLINE = "GROW HEAVY, CRASH DOWN"


def spaced(dice: Dice, first: int) -> range:
    return range(first + dice.roll(MEAL_SPACING), MEALS_TO, MEAL_SPACING)


def floors(sketch: Sketch, dice: Dice) -> None:
    for index, row in enumerate(PLATFORM_ROWS):
        sketch.fill(row, WALL * len(INTERIOR))
        first = (NEAR_PATCH if index % 2 else FAR_PATCH) + dice.roll(PATCH_SHIFT)
        for column in range(first, first + PATCH):
            sketch.put(column, row, CRUMBLE)


def ladder(sketch: Sketch, dice: Dice, ramp: Ramp, power: int) -> list[int]:
    values: list[int] = []
    for column in sorted(dice.shuffled(spaced(dice, TOP_MEALS_FROM))[: ramp.crash_meals]):
        values.append(bite_below(dice, power + sum(values)))
        sketch.add_foe(column, STOREY_ROWS[TOP], SITTER, values[-1])
    return values


def bonuses(sketch: Sketch, dice: Dice, ramp: Ramp, heavy: int) -> None:
    kinds = tuple(kind for kind in CRASH_KINDS if kind in ramp.kinds)
    for row in STOREY_ROWS[:TOP]:
        for column in dice.shuffled(spaced(dice, BONUS_FROM))[: ramp.bonus_meals]:
            sketch.add_foe(column, row, dice.pick(kinds), bite_below(dice, heavy))


def crash_design(dice: Dice, ramp: Ramp) -> Design:
    sketch = blank_sketch()
    floors(sketch, dice)
    sketch.put(INTERIOR.start, STOREY_ROWS[TOP], START)
    power = ramp.start_power(dice)
    values = ladder(sketch, dice, ramp, power)
    heavy = power + sum(values)
    bonuses(sketch, dice, ramp, heavy)
    ground = STOREY_ROWS[0]
    sketch.put(DOOR_COLUMN, ground, DOOR)
    sketch.add_foe(WARDEN_COLUMN, ground, WARDEN, dice.between(heavy // 2, heavy - 1))
    medium = power + sum(values[: (len(values) + 1) // 2])
    return Design(sketch.plan(dice.flip()), TAGLINE, power, (medium, heavy))
