from retrospeedlab.games.cinderhook.layout import STAGE_CLOCK
from retrospeedlab.games.cinderhook.motion import hero_pixel
from retrospeedlab.games.cinderhook.solids import on_nails
from retrospeedlab.games.cinderhook.terrain import HALF, Course, Drip, Stream
from retrospeedlab.games.cinderhook.tuning import (
    DRIP_FORM,
    DRIP_SPEED,
    FALL_LIMIT,
    HERO_HALF_HEIGHT,
    HERO_HALF_WIDTH,
    STREAM_WARN,
    TILE,
    VENT_LIFT,
)
from retrospeedlab.games.shared.ram import Memory, word

STREAM_OFF, STREAM_WARNING, STREAM_ON = range(3)
DROP_HALF_WIDTH, DROP_HALF_HEIGHT = 2, 3
STREAM_INSET = 2

Box = tuple[int, int, int, int]


def drip_drop(drip: Drip, clock: int) -> tuple[int, int] | None:
    moment = (clock + drip.phase) % drip.period
    if moment < DRIP_FORM:
        return None
    y = (drip.y + 1) * TILE + (moment - DRIP_FORM) * DRIP_SPEED
    if y > drip.bottom * TILE:
        return None
    return drip.x * TILE + HALF, y


def stream_state(stream: Stream, clock: int) -> int:
    moment = (clock + stream.phase) % stream.period
    if moment < stream.period // 2:
        return STREAM_ON
    return STREAM_WARNING if moment >= stream.period - STREAM_WARN else STREAM_OFF


def stream_box(stream: Stream) -> Box:
    left = stream.x * TILE + STREAM_INSET
    return left, stream.y * TILE, (stream.x + stream.width) * TILE - STREAM_INSET, stream.bottom * TILE


def hero_box(ram: Memory) -> Box:
    x, y = hero_pixel(ram)
    return x - HERO_HALF_WIDTH, y - HERO_HALF_HEIGHT, x + HERO_HALF_WIDTH, y + HERO_HALF_HEIGHT


def overlaps(first: Box, second: Box) -> bool:
    return first[0] < second[2] and second[0] < first[2] and first[1] < second[3] and second[1] < first[3]


def vent_lift(ram: Memory, course: Course) -> int:
    x, y = hero_pixel(ram)
    for vent in course.vents:
        if vent.x * TILE <= x < (vent.x + vent.width) * TILE and vent.y * TILE <= y < vent.bottom * TILE:
            return VENT_LIFT
    return 0


def doused(ram: Memory, course: Course) -> bool:
    clock = word(ram, STAGE_CLOCK)
    box = hero_box(ram)
    for drip in course.drips:
        drop = drip_drop(drip, clock)
        if drop is not None:
            area = (drop[0] - DROP_HALF_WIDTH, drop[1] - DROP_HALF_HEIGHT, drop[0] + DROP_HALF_WIDTH, drop[1] + 1)
            if overlaps(box, area):
                return True
    return any(
        stream_state(stream, clock) == STREAM_ON and overlaps(box, stream_box(stream)) for stream in course.streams
    )


def hazard_hit(ram: Memory, course: Course) -> bool:
    x, y = hero_pixel(ram)
    return y > FALL_LIMIT or on_nails(course, x, y) or doused(ram, course)
