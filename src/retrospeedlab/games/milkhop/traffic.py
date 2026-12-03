from collections.abc import Iterator

from retrospeedlab.games.milkhop.codes import BRIDGE, WET
from retrospeedlab.games.milkhop.lanes import District, Lane
from retrospeedlab.games.milkhop.layout import CLOCK, LANE_OFFSETS, REVERSED
from retrospeedlab.games.milkhop.tuning import BELL_LEAD, FOOTING_SLACK, HIT_INSET, SUBPIXELS, TILE
from retrospeedlab.games.shared.ram import Memory, set_word, word

OFFSET_SIZE = 2


def velocity(ram: Memory, lane: Lane) -> int:
    return -lane.speed if ram[REVERSED] else lane.speed


def offset(ram: Memory, row: int) -> int:
    return word(ram, LANE_OFFSETS + row * OFFSET_SIZE)


def reset_traffic(ram: bytearray, district: District) -> None:
    for row in range(len(district.lanes)):
        set_word(ram, LANE_OFFSETS + row * OFFSET_SIZE, 0)


def advance_traffic(ram: bytearray, district: District) -> None:
    for row, lane in enumerate(district.lanes):
        if lane.speed:
            address = LANE_OFFSETS + row * OFFSET_SIZE
            set_word(ram, address, (word(ram, address) + velocity(ram, lane)) % (lane.period * SUBPIXELS))


def phase(lane: Lane, clock: int) -> int:
    return clock % (lane.down + lane.up)


def raised_at(lane: Lane, clock: int) -> bool:
    return lane.kind == BRIDGE and phase(lane, clock) >= lane.down


def ringing_at(lane: Lane, clock: int) -> bool:
    return lane.kind == BRIDGE and lane.down - BELL_LEAD <= phase(lane, clock) < lane.down


def raised(ram: Memory, lane: Lane) -> bool:
    return raised_at(lane, word(ram, CLOCK))


def bell_starts(ram: Memory, lane: Lane) -> bool:
    return lane.kind == BRIDGE and phase(lane, word(ram, CLOCK)) == lane.down - BELL_LEAD


def lane_spans(lane: Lane, shift: int) -> Iterator[tuple[int, int, int]]:
    for thing in lane.things:
        left = (thing.x + shift) % lane.period
        yield left, thing.length, thing.kind
        yield left - lane.period, thing.length, thing.kind


def spans(ram: Memory, row: int, lane: Lane) -> Iterator[tuple[int, int, int]]:
    return lane_spans(lane, offset(ram, row) // SUBPIXELS)


def hits(ram: Memory, district: District, row: int, x: int) -> bool:
    lane = district.lanes[row]
    body_left, body_right = x + HIT_INSET, x + TILE - HIT_INSET
    return any(left < body_right and body_left < left + length for left, length, _ in spans(ram, row, lane))


def footing(ram: Memory, district: District, row: int, x: int) -> bool:
    lane = district.lanes[row]
    if lane.kind not in WET:
        return True
    if raised(ram, lane):
        return False
    center = x + TILE // 2
    return any(
        left - FOOTING_SLACK <= center < left + length + FOOTING_SLACK for left, length, _ in spans(ram, row, lane)
    )
