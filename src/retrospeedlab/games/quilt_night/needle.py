from retrospeedlab.games.quilt_night.claim import close_stitch
from retrospeedlab.games.quilt_night.cloth import OPEN, OPPOSITE, SEAM, STEPS, Point, edge, heading_to, on_seam, stepped
from retrospeedlab.games.quilt_night.codes import (
    DIRECTIONS,
    DOWN,
    EMPTY,
    FRAY,
    HALT,
    LEFT,
    REEL,
    RIGHT,
    SPOOL_BANNER,
    TICK,
    UP,
)
from retrospeedlab.games.quilt_night.effects import banner, signal
from retrospeedlab.games.quilt_night.layout import (
    FRAME,
    HEADING,
    NEEDLE_X,
    NEEDLE_Y,
    REELING,
    STILL,
    STITCH_LENGTH,
    STITCHING,
    TICKS,
)
from retrospeedlab.games.quilt_night.pins import pinned
from retrospeedlab.games.quilt_night.stitch import (
    drop_stitch,
    fray_progress,
    last_point,
    pixels,
    pop_point,
    push_point,
    set_fray,
    steps_used,
    stitch_points,
)
from retrospeedlab.games.quilt_night.tuning import (
    BYTE_LIMIT,
    CELL,
    FRAY_DELAY,
    FRAY_SPEED,
    REEL_SPEED,
    SEAM_SPEED,
    STITCH_REST_EVERY,
    STITCH_SPEED,
)
from retrospeedlab.games.shared import pad
from retrospeedlab.games.shared.ram import Memory

PAD_BITS = {UP: pad.UP, DOWN: pad.DOWN, LEFT: pad.LEFT, RIGHT: pad.RIGHT}
FRAY_SOUND_EVERY = 8
TICK_EVERY = 2


def needle_spot(ram: Memory) -> tuple[int, int]:
    return ram[NEEDLE_X], ram[NEEDLE_Y]


def needle_point(ram: Memory) -> Point:
    return ram[NEEDLE_X] // CELL, ram[NEEDLE_Y] // CELL


def aligned(ram: Memory) -> bool:
    return ram[NEEDLE_X] % CELL == 0 and ram[NEEDLE_Y] % CELL == 0


def place_needle(ram: bytearray, point: Point) -> None:
    ram[NEEDLE_X], ram[NEEDLE_Y] = pixels(point)
    drop_stitch(ram, HALT)


def wanted(held: int, heading: int) -> list[int]:
    pressed = [direction for direction in DIRECTIONS if held & PAD_BITS[direction]]
    if heading == HALT:
        return pressed
    turns = [direction for direction in pressed if direction not in (heading, OPPOSITE[heading])]
    return turns + [direction for direction in (heading, OPPOSITE[heading]) if direction in pressed]


def can_start(ram: Memory, point: Point, direction: int, spool: int) -> bool:
    return spool > 0 and edge(ram, point, direction) == OPEN and not pinned(ram, stepped(point, direction))


def can_stitch(ram: Memory, point: Point, direction: int, spool: int) -> bool:
    target = stepped(point, direction)
    if steps_used(ram) >= spool or edge(ram, point, direction) != OPEN or pinned(ram, target):
        return False
    points = stitch_points(ram)
    return target not in points or (target == points[0] and len(points) > 2)


def choose(ram: bytearray, held: int, spool: int) -> bool:
    point = needle_point(ram)
    for direction in wanted(held, ram[HEADING]):
        if ram[STITCHING]:
            if can_stitch(ram, point, direction, spool):
                ram[HEADING] = direction
                return True
            continue
        if edge(ram, point, direction) == SEAM:
            ram[HEADING] = direction
            return True
        if held & pad.A and can_start(ram, point, direction, spool):
            ram[STITCHING], ram[HEADING] = 1, direction
            push_point(ram, point)
            signal(ram, TICK)
            return True
    ram[HEADING] = HALT
    return False


def step_pixel(ram: bytearray) -> None:
    dx, dy = STEPS[ram[HEADING]]
    ram[NEEDLE_X], ram[NEEDLE_Y] = ram[NEEDLE_X] + dx, ram[NEEDLE_Y] + dy


def reach_point(ram: bytearray, spool: int) -> None:
    point = needle_point(ram)
    push_point(ram, point)
    if on_seam(ram, point):
        close_stitch(ram)
        return
    ram[TICKS] = (ram[TICKS] + 1) & BYTE_LIMIT
    if ram[TICKS] % TICK_EVERY == 0:
        signal(ram, TICK)
    if steps_used(ram) >= spool:
        signal(ram, EMPTY)
        banner(ram, SPOOL_BANNER)


def reel(ram: bytearray) -> None:
    if not ram[REELING]:
        signal(ram, REEL)
    ram[REELING], ram[STILL] = 1, 0
    for _ in range(REEL_SPEED):
        if aligned(ram) and needle_point(ram) == last_point(ram):
            if ram[STITCH_LENGTH] <= 1:
                drop_stitch(ram, HALT)
                return
            pop_point(ram)
        ram[HEADING] = heading_to(needle_spot(ram), pixels(last_point(ram)))
        step_pixel(ram)
    set_fray(ram, fray_progress(ram) - FRAY_SPEED)


def thread_length(ram: Memory) -> int:
    x, y = pixels(last_point(ram))
    return steps_used(ram) * CELL + abs(ram[NEEDLE_X] - x) + abs(ram[NEEDLE_Y] - y)


def burn_fray(ram: bytearray, moved: bool) -> None:
    if moved:
        ram[STILL] = 0
        set_fray(ram, fray_progress(ram) - FRAY_SPEED)
        return
    ram[STILL] = min(BYTE_LIMIT, ram[STILL] + 1)
    if ram[STILL] <= FRAY_DELAY:
        return
    set_fray(ram, fray_progress(ram) + FRAY_SPEED)
    if ram[FRAME] % FRAY_SOUND_EVERY == 0:
        signal(ram, FRAY)


def frayed(ram: Memory) -> bool:
    return bool(ram[STITCHING]) and fray_progress(ram) >= thread_length(ram)


def update_needle(ram: bytearray, held: int, spool: int) -> None:
    if ram[STITCHING] and held & pad.B:
        reel(ram)
        return
    ram[REELING] = 0
    if ram[STITCHING] and ram[FRAME] % STITCH_REST_EVERY == 0:
        return
    moved = 0
    budget = SEAM_SPEED if not ram[STITCHING] else STITCH_SPEED
    for _ in range(budget):
        if ram[STITCHING] and moved >= STITCH_SPEED:
            break
        if aligned(ram) and not choose(ram, held, spool):
            break
        step_pixel(ram)
        moved += 1
        if aligned(ram) and ram[STITCHING]:
            reach_point(ram, spool)
            if not ram[STITCHING]:
                break
    if ram[STITCHING]:
        burn_fray(ram, bool(moved))
