from retrospeedlab.games.sumspire.codes import FLIER, SITTER, WALKER, WARDEN
from retrospeedlab.games.sumspire.plans import FloorPlan

CRASH_ROWS = (
    "################",
    "#..............#",
    "#P..a......D...#",
    "#===xxxx.====..#",
    "#..............#",
    "#.b.c..........#",
    "#=====xxxx.==..#",
    "#.............s#",
    "#......d.e.....#",
    "#==xxx=====....#",
    "#..............#",
    "#....f...W...s.#",
    "################",
)
MEALS = "abcdef"
KINDS = (SITTER, SITTER, WALKER, SITTER, WALKER, SITTER)


def mirrored(rows: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(row[::-1] for row in rows)


def crash_floor(flip: bool, meals: tuple[int, ...], warden: int) -> FloorPlan:
    if len(meals) != len(MEALS):
        raise ValueError(f"A crash floor serves {len(MEALS)} meals, not {len(meals)}")
    foes = {marker: (kind, value) for marker, kind, value in zip(MEALS, KINDS, meals)}
    return FloorPlan(mirrored(CRASH_ROWS) if flip else CRASH_ROWS, {**foes, "W": (WARDEN, warden)})


SPRING_ROWS = (
    "################",
    "#..............#",
    "#.D.....e...W..#",
    "#==============#",
    "#......g.......#",
    "#....c....d....#",
    "#.s=========s..#",
    "#..............#",
    "#..............#",
    "#..............#",
    "#..............#",
    "#P.a..s..b.s...#",
    "################",
)
SPRING_MEALS = "abcde"
SPRING_KINDS = (SITTER, WALKER, SITTER, WALKER, SITTER)


def spring_floor(flip: bool, meals: tuple[int, ...], hazard: int, warden: int) -> FloorPlan:
    if len(meals) != len(SPRING_MEALS):
        raise ValueError(f"A spring floor serves {len(SPRING_MEALS)} meals, not {len(meals)}")
    foes = {marker: (kind, value) for marker, kind, value in zip(SPRING_MEALS, SPRING_KINDS, meals)}
    rows = mirrored(SPRING_ROWS) if flip else SPRING_ROWS
    return FloorPlan(rows, {**foes, "g": (FLIER, hazard), "W": (WARDEN, warden)})
