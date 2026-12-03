from collections.abc import Callable
from dataclasses import dataclass

from retrospeedlab.games.counterfall.endless_canvas import CEILING, FLOOR, Canvas, Dice
from retrospeedlab.games.counterfall.plans import Saw

DIFFICULTY_CAP = 16
PILLAR_GAP = 3
BELT_FORCED = 6
GRINDER_SLOWEST, GRINDER_FASTEST, GRINDER_RAMP = 84, 40, 3
SWEEP_SLOWEST, SWEEP_FASTEST, SWEEP_RAMP = 70, 36, 2
SWEEP_MARGIN = 2
POCKET = 2
POCKET_DEPTH = 2

Build = Callable[[Canvas, Dice, int, int, int], tuple[Saw, ...]]


@dataclass(slots=True, frozen=True)
class Section:
    unlock: int
    narrowest: int
    widest: int
    build: Build

    def width(self, dice: Dice, difficulty: int) -> int:
        return self.narrowest + dice.roll(1 + (self.widest - self.narrowest) * difficulty // DIFFICULTY_CAP)


def period(slowest: int, fastest: int, ramp: int, difficulty: int) -> int:
    return max(fastest, slowest - difficulty * ramp)


def spikes(canvas: Canvas, dice: Dice, start: int, width: int, difficulty: int) -> tuple[Saw, ...]:
    canvas.spike(dice.roll(2), start, width)
    return ()


def pillar(canvas: Canvas, dice: Dice, start: int, width: int, difficulty: int) -> tuple[Saw, ...]:
    top, bottom = canvas.corridor.top, canvas.corridor.bottom
    rows = (top + PILLAR_GAP, bottom + 1) if dice.roll(2) == FLOOR else (top, bottom + 1 - PILLAR_GAP)
    canvas.fill(rows, (start, start + width), "#")
    return ()


def belt(canvas: Canvas, dice: Dice, start: int, width: int, difficulty: int) -> tuple[Saw, ...]:
    lane = dice.roll(2)
    canvas.surface(lane, start, width, dice.pick("<>"))
    if difficulty >= BELT_FORCED:
        canvas.spike(1 - lane, start, width)
    return ()


def grinder(canvas: Canvas, dice: Dice, start: int, width: int, difficulty: int) -> tuple[Saw, ...]:
    top, bottom = canvas.corridor.top, canvas.corridor.bottom
    frames = period(GRINDER_SLOWEST, GRINDER_FASTEST, GRINDER_RAMP, difficulty)
    return (Saw(start + width // 2, top + 1, 0, bottom - top - 1, frames, dice.roll(2 * frames)),)


def sweep(canvas: Canvas, dice: Dice, start: int, width: int, difficulty: int) -> tuple[Saw, ...]:
    row = canvas.corridor.saw_row(dice.roll(2))
    frames = period(SWEEP_SLOWEST, SWEEP_FASTEST, SWEEP_RAMP, difficulty)
    travel = width - 2 * SWEEP_MARGIN
    return (Saw(start + SWEEP_MARGIN, row, travel, 0, frames, dice.roll(2 * frames)),)


def bridge(canvas: Canvas, dice: Dice, start: int, width: int, difficulty: int) -> tuple[Saw, ...]:
    floor = canvas.corridor.surface_row(FLOOR)
    pocket = (start + 1, start + 1 + POCKET)
    canvas.fill((floor, floor + POCKET_DEPTH), pocket, "W")
    canvas.fill((floor + POCKET_DEPTH, floor + POCKET_DEPTH + 1), pocket, "^")
    canvas.spike(CEILING, start, width)
    return ()


SECTIONS = (
    Section(0, 3, 7, spikes),
    Section(0, 2, 4, pillar),
    Section(2, 4, 7, belt),
    Section(3, 4, 4, grinder),
    Section(5, 4, 4, bridge),
    Section(7, 6, 8, sweep),
)
