from retrospeedlab.games.quilt_night.cloth import Point
from retrospeedlab.games.quilt_night.layout import (
    FRAY,
    HEADING,
    REELING,
    STILL,
    STITCH,
    STITCH_LENGTH,
    STITCH_SLOTS,
    STITCHING,
)
from retrospeedlab.games.quilt_night.tuning import CELL
from retrospeedlab.games.shared.ram import Memory, set_word, word

POINT_SIZE = 2


def stitch_points(ram: Memory) -> list[Point]:
    count = min(ram[STITCH_LENGTH], STITCH_SLOTS)
    return [(ram[STITCH + index * POINT_SIZE], ram[STITCH + index * POINT_SIZE + 1]) for index in range(count)]


def push_point(ram: bytearray, point: Point) -> None:
    index = ram[STITCH_LENGTH]
    if index >= STITCH_SLOTS:
        raise ValueError("The stitch is longer than its slots")
    ram[STITCH + index * POINT_SIZE], ram[STITCH + index * POINT_SIZE + 1] = point
    ram[STITCH_LENGTH] = index + 1


def pop_point(ram: bytearray) -> None:
    ram[STITCH_LENGTH] = max(0, ram[STITCH_LENGTH] - 1)


def last_point(ram: Memory) -> Point:
    index = ram[STITCH_LENGTH] - 1
    return ram[STITCH + index * POINT_SIZE], ram[STITCH + index * POINT_SIZE + 1]


def steps_used(ram: Memory) -> int:
    return max(0, ram[STITCH_LENGTH] - 1)


def pixels(point: Point) -> tuple[int, int]:
    return point[0] * CELL, point[1] * CELL


def fray_progress(ram: Memory) -> int:
    return word(ram, FRAY)


def set_fray(ram: bytearray, value: int) -> None:
    set_word(ram, FRAY, max(0, value))


def drop_stitch(ram: bytearray, heading: int) -> None:
    ram[STITCH_LENGTH], ram[STITCHING], ram[REELING], ram[STILL], ram[HEADING] = 0, 0, 0, 0, heading
    set_fray(ram, 0)
