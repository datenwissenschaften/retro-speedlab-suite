from dataclasses import dataclass
from itertools import groupby

from retrospeedlab.games.milkhop.codes import BARGE, BIKE, BRIDGE, CANAL, CART, DECK, PATH, PUNT, QUAY, ROAD, SWAN, TRAM
from retrospeedlab.games.milkhop.tuning import COLUMNS, ROWS, SCREEN_WIDTH, TILE

EMPTY = "."
DECK_SYMBOL = "="
UNITS = {"T": (TRAM, 3), "C": (CART, 2), "b": (BIKE, 1), "s": (SWAN, 1), "B": (BARGE, 4), "P": (PUNT, 2)}
MIDDLE_LANES = ROWS - 2


@dataclass(slots=True, frozen=True)
class Thing:
    kind: int
    x: int
    length: int


@dataclass(slots=True, frozen=True)
class Lane:
    kind: int
    speed: int
    period: int
    things: tuple[Thing, ...]
    down: int
    up: int


@dataclass(slots=True, frozen=True)
class District:
    name: str
    lanes: tuple[Lane, ...]
    orders: tuple[int, ...]


def run_things(symbol: str, start: int, cells: int) -> list[Thing]:
    if symbol == DECK_SYMBOL:
        return [Thing(DECK, start * TILE, cells * TILE)]
    if symbol not in UNITS:
        raise ValueError(f"Unknown lane symbol {symbol!r}")
    kind, size = UNITS[symbol]
    if cells % size:
        raise ValueError(f"A run of {symbol!r} must be a multiple of {size} cells, not {cells}")
    return [Thing(kind, (start + offset) * TILE, size * TILE) for offset in range(0, cells, size)]


def parse_things(pattern: str) -> tuple[Thing, ...]:
    things: list[Thing] = []
    start = 0
    for symbol, run in groupby(pattern):
        cells = len(list(run))
        if symbol != EMPTY:
            things += run_things(symbol, start, cells)
        start += cells
    return tuple(things)


def lane(kind: int, pattern: str, speed: int) -> Lane:
    if len(pattern) * TILE < SCREEN_WIDTH:
        raise ValueError(f"A lane pattern spans at least {COLUMNS} cells, not {len(pattern)}")
    return Lane(kind, speed, len(pattern) * TILE, parse_things(pattern), 0, 0)


def quay() -> Lane:
    return lane(QUAY, EMPTY * COLUMNS, 0)


def road(pattern: str, speed: int) -> Lane:
    return lane(ROAD, pattern, speed)


def path(pattern: str, speed: int) -> Lane:
    return lane(PATH, pattern, speed)


def canal(pattern: str, speed: int) -> Lane:
    return lane(CANAL, pattern, speed)


def bridge(pattern: str, down: int, up: int) -> Lane:
    return Lane(BRIDGE, 0, len(pattern) * TILE, parse_things(pattern), down, up)


def district(name: str, middle: tuple[Lane, ...], orders: tuple[int, ...]) -> District:
    if len(middle) != MIDDLE_LANES:
        raise ValueError(f"A district has {MIDDLE_LANES} lanes between its quays, not {len(middle)}")
    if not orders or not all(0 <= column < COLUMNS for column in orders):
        raise ValueError(f"Door columns lie between 0 and {COLUMNS - 1}: {orders}")
    return District(name, (quay(), *middle, quay()), orders)
