from dataclasses import dataclass
from functools import lru_cache

from retrospeedlab.games.counterfall.areas import AREAS
from retrospeedlab.games.counterfall.codes import EAST, NEXT_AREA, WEST
from retrospeedlab.games.counterfall.endless_canvas import Canvas, Corridor, Dice
from retrospeedlab.games.counterfall.endless_sections import DIFFICULTY_CAP, SECTIONS
from retrospeedlab.games.counterfall.grid import Room, compile_room
from retrospeedlab.games.counterfall.plans import RoomPlan, Saw
from retrospeedlab.games.counterfall.tuning import COLUMNS, ROWS
from retrospeedlab.games.shared.endless import level_seed

OPENINGS = (10, 12, 14)
ENTRY_REST, EXIT_REST = 4, 3
START_COLUMN = 2
REST_WIDEST, REST_TIGHTEST, REST_STEP = 5, 2, 4
ROOMS_FEWEST, ROOM_STEP = 2, 6
BELLS_MOST, BELL_STEP = 2, 4
CACHED_LEVELS = 8
FIRST_WORDS = ("RUSTED", "HOLLOW", "SILENT", "CROOKED", "GILDED", "BURNT", "SUNKEN", "IRON", "COLD", "HUSHED")
LAST_WORDS = ("SPINDLE", "CISTERN", "GANTRY", "FLUE", "RATCHET", "SLUICE", "WINCH", "VAULT", "DRAIN", "GEARPIT")


@dataclass(slots=True, frozen=True)
class EndlessLevel:
    corridor: Corridor
    rooms: tuple[Room, ...]


def difficulty_of(number: int) -> int:
    return min(number, DIFFICULTY_CAP)


def area_of(number: int) -> int:
    return number % len(AREAS)


def exits(index: int, count: int) -> tuple[tuple[int, int], ...]:
    east = NEXT_AREA if index == count - 1 else index + 1
    return ((EAST, east),) if index == 0 else ((WEST, index - 1), (EAST, east))


def ring(canvas: Canvas, column: int) -> None:
    canvas.mark(canvas.corridor.top, column, "C")
    canvas.mark(canvas.corridor.bottom, column, "C")


def fill_sections(canvas: Canvas, dice: Dice, difficulty: int) -> tuple[Saw, ...]:
    saws: list[Saw] = []
    rest = max(REST_TIGHTEST, REST_WIDEST - difficulty // REST_STEP)
    bells = max(0, BELLS_MOST - difficulty // BELL_STEP)
    pool = tuple(section for section in SECTIONS if section.unlock <= difficulty)
    column = ENTRY_REST
    while True:
        room_left = COLUMNS - EXIT_REST - rest - column
        fitting = tuple(section for section in pool if section.narrowest <= room_left)
        if not fitting:
            return tuple(saws)
        section = dice.pick(fitting)
        width = min(room_left, section.width(dice, difficulty))
        saws.extend(section.build(canvas, dice, column, width, difficulty))
        column += width
        if bells:
            ring(canvas, column + rest // 2)
            bells -= 1
        column += rest


def room_plan(dice: Dice, difficulty: int, corridor: Corridor, index: int, count: int) -> RoomPlan:
    canvas = Canvas(corridor)
    saws = fill_sections(canvas, dice, difficulty)
    if index == 0:
        canvas.fill((0, ROWS), (0, 1), "#")
        canvas.mark(corridor.bottom, START_COLUMN, "S")
    return canvas.plan(f"{dice.pick(FIRST_WORDS)} {dice.pick(LAST_WORDS)}", exits(index, count), saws)


@lru_cache(maxsize=CACHED_LEVELS)
def endless_level(seed: int, number: int) -> EndlessLevel:
    dice = Dice(level_seed(seed, number))
    difficulty = difficulty_of(number)
    opening = dice.pick(OPENINGS)
    corridor = Corridor((ROWS - opening) // 2, (ROWS - opening) // 2 + opening - 1)
    count = ROOMS_FEWEST + difficulty // ROOM_STEP
    plans = tuple(room_plan(dice, difficulty, corridor, index, count) for index in range(count))
    return EndlessLevel(corridor, tuple(compile_room(plan) for plan in plans))
