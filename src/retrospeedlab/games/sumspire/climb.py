from retrospeedlab.games.sumspire.codes import FLIER, WARDEN
from retrospeedlab.games.sumspire.dice import Dice
from retrospeedlab.games.sumspire.menu import Meal, menu, priced
from retrospeedlab.games.sumspire.ramp import Ramp
from retrospeedlab.games.sumspire.sketch import (
    AIR,
    DOOR,
    INTERIOR,
    PLATFORM_ROWS,
    START,
    STOREY_ROWS,
    TOP,
    Design,
    Sketch,
    blank_sketch,
)
from retrospeedlab.games.sumspire.tuning import POWER_LIMIT

LEDGE, SPIKE = "=", "^"
SUPPORTS = "#="
GAP, MIN_SEGMENT, MOST_GAPS = 2, 3, 2
START_ROOM, FOE_ROOM, WARDEN_STEP = 2, 1, 2
SUMMIT_LENGTHS, MIN_SIDE = (4, 5), 2
CEILING_STEP = 2
MIN_LAUNCHES = 3
SPIKED_STOREYS = 2
NEVER = POWER_LIMIT + 1
TAGLINE = "CLIMB, SWALLOW, ESCAPE"

Taken = set[tuple[int, int]]


def ledge_line(dice: Dice) -> str:
    gaps = 1 + dice.roll(MOST_GAPS)
    lengths = [MIN_SEGMENT] * (gaps + 1)
    for _ in range(len(INTERIOR) - gaps * GAP - MIN_SEGMENT * len(lengths)):
        lengths[dice.roll(len(lengths))] += 1
    return (AIR * GAP).join(LEDGE * length for length in lengths)


def standable(sketch: Sketch, column: int, row: int) -> bool:
    return sketch.at(column, row) == AIR and sketch.at(column, row + 1) in SUPPORTS


def reserve(taken: Taken, column: int, row: int, room: int) -> None:
    taken.update((near, row) for near in range(column - room, column + room + 1))


def free_columns(sketch: Sketch, taken: Taken, row: int) -> list[int]:
    free = [column for column in INTERIOR if standable(sketch, column, row) and (column, row) not in taken]
    if not free:
        raise ValueError(f"Storey row {row} has no free tile left")
    return free


def summit(sketch: Sketch, dice: Dice) -> int:
    middle = dice.between(*SUMMIT_LENGTHS)
    left = dice.between(MIN_SIDE, len(INTERIOR) - 2 * GAP - middle - MIN_SIDE)
    right = len(INTERIOR) - 2 * GAP - middle - left
    sketch.fill(PLATFORM_ROWS[-1], (AIR * GAP).join(LEDGE * length for length in (left, middle, right)))
    first, last = INTERIOR.start + left + GAP, INTERIOR.start + left + GAP + middle - 1
    door, warden = (first, first + WARDEN_STEP) if dice.flip() else (last, last - WARDEN_STEP)
    sketch.put(door, STOREY_ROWS[TOP], DOOR)
    return warden


def launches(sketch: Sketch, storey: int) -> int:
    row = STOREY_ROWS[storey]
    return sum(standable(sketch, column, row) and sketch.at(column, row - CEILING_STEP) == LEDGE for column in INTERIOR)


def place_meal(sketch: Sketch, dice: Dice, taken: Taken, meal: Meal, value: int) -> None:
    row = STOREY_ROWS[meal.storey]
    column = dice.pick(free_columns(sketch, taken, row))
    reserve(taken, column, row, FOE_ROOM)
    sketch.add_foe(column, row - 1 if meal.kind == FLIER else row, meal.kind, value)


def spikeable(sketch: Sketch, taken: Taken, cells: range, row: int) -> bool:
    return all(
        column in INTERIOR
        and standable(sketch, column, row)
        and (column, row) not in taken
        and sketch.at(column, row - CEILING_STEP) == LEDGE
        for column in cells
    )


def spike_pit(sketch: Sketch, dice: Dice, taken: Taken, storey: int, width: int) -> None:
    row = STOREY_ROWS[storey]
    for column in dice.shuffled(INTERIOR):
        cells = range(column, column + width)
        if not spikeable(sketch, taken, cells, row):
            continue
        for cell in cells:
            sketch.put(cell, row, SPIKE)
        if launches(sketch, storey) >= MIN_LAUNCHES:
            reserve(taken, column, row, width)
            return
        for cell in cells:
            sketch.put(cell, row, AIR)


def climb_design(dice: Dice, ramp: Ramp) -> Design:
    sketch, taken = blank_sketch(), Taken()
    for row in PLATFORM_ROWS[:-1]:
        sketch.fill(row, ledge_line(dice))
    warden = summit(sketch, dice)
    start = dice.pick((INTERIOR.start, INTERIOR.stop - 1))
    sketch.put(start, STOREY_ROWS[0], START)
    reserve(taken, start, STOREY_ROWS[0], START_ROOM)
    meals, power = menu(dice, ramp), ramp.start_power(dice)
    values = priced(dice, meals, power)
    for meal, value in zip(meals, values):
        place_meal(sketch, dice, taken, meal, value)
    for pit in range(ramp.spikes):
        spike_pit(sketch, dice, taken, pit % SPIKED_STOREYS, ramp.spike_width)
    required = power + sum(values[: len(values) - ramp.slack])
    sketch.add_foe(warden, STOREY_ROWS[TOP], WARDEN, dice.between(max(1, required // 2), required - 1))
    medium = power + sum(values[: len(values) // 2])
    return Design(sketch.plan(False), TAGLINE, power, (medium, NEVER))
