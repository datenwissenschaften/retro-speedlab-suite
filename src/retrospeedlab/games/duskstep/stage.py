from functools import lru_cache

from retrospeedlab.games.duskstep.campaign import CAMPAIGN, FINALE_NAME, FINALE_ROUTE
from retrospeedlab.games.duskstep.endless_segments import endless_segment
from retrospeedlab.games.duskstep.layout import CLEARED, ENDLESS, ROUTE, RUN_SEED
from retrospeedlab.games.duskstep.street import FLOOR, Column, Route, Segment, segment
from retrospeedlab.games.duskstep.tuning import SEGMENT_COLUMNS, SEGMENT_WIDTH
from retrospeedlab.games.shared.ram import Memory, word

GENERATED_KEPT = 16
TAIL = segment("tail", "_" * SEGMENT_COLUMNS, "_" * SEGMENT_COLUMNS, 0)


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, CLEARED)


def route_index(ram: Memory) -> int:
    return min(ram[ROUTE], FINALE_ROUTE)


def at_finale(ram: Memory) -> bool:
    return not in_endless(ram) and route_index(ram) == FINALE_ROUTE


def current_route(ram: Memory) -> Route:
    return CAMPAIGN[route_index(ram)]


@lru_cache(maxsize=GENERATED_KEPT)
def generated(seed: int, number: int) -> Segment:
    return endless_segment(seed, number)


def segment_at(ram: Memory, index: int) -> Segment:
    if in_endless(ram):
        return generated(word(ram, RUN_SEED), index)
    segments = current_route(ram).segments
    return segments[index] if index < len(segments) else TAIL


def column(ram: Memory, layer: int, number: int) -> Column:
    if number < 0:
        return FLOOR
    return segment_at(ram, number // SEGMENT_COLUMNS).layers[layer][number % SEGMENT_COLUMNS]


def route_end(ram: Memory) -> int:
    return len(current_route(ram).segments) * SEGMENT_WIDTH


def route_name(ram: Memory) -> str:
    if in_endless(ram):
        return "ENDLESS STREET"
    return FINALE_NAME if at_finale(ram) else current_route(ram).name
