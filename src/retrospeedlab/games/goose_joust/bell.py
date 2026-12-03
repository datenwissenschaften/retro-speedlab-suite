from math import isqrt

from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.body import set_velocity, spot, wrapped
from retrospeedlab.games.goose_joust.codes import BELL, CLANG, TOLL
from retrospeedlab.games.goose_joust.layout import BODY_X, BODY_Y, CLOCK, HERO, STUN
from retrospeedlab.games.goose_joust.riders import bodies, daze
from retrospeedlab.games.goose_joust.trig import UNIT, cosine, sine, swing
from retrospeedlab.games.goose_joust.tuning import ARENA_WIDTH, DAZE_FRAMES, STUN_FRAMES, SUB
from retrospeedlab.games.shared.ram import Memory, set_word, word

PIVOT_X, PIVOT_Y = 128, 10
ROPE = 64
SWAY, SWAY_PERIOD = 34, 300
BELL_RADIUS = 15
BODY_RADIUS = 7
BODY_MIDDLE = 8
BUMP, BUMP_LIFT = 30, 14
TOLL_PERIOD, TOLL_WARNING = 480, 60
TOLL_REACH, STUN_REACH = 112, 48
TOLL_SHOVE = 22


def bell_center(time: int) -> tuple[int, int]:
    angle = swing(time, SWAY_PERIOD, SWAY)
    return PIVOT_X + sine(angle) * ROPE // UNIT, PIVOT_Y + cosine(angle) * ROPE // UNIT


def toll_warning(time: int) -> bool:
    return time % TOLL_PERIOD >= TOLL_PERIOD - TOLL_WARNING


def toll_age(time: int) -> int:
    return time % TOLL_PERIOD


def gap(ram: Memory, base: int, center: tuple[int, int]) -> tuple[int, int]:
    x, y = spot(ram, base)
    return wrapped(x - center[0]), y - BODY_MIDDLE - center[1]


def bump(ram: bytearray, base: int, center: tuple[int, int]) -> bool:
    dx, dy = gap(ram, base, center)
    reach = BELL_RADIUS + BODY_RADIUS
    distance = isqrt(dx * dx + dy * dy)
    if distance >= reach:
        return False
    side = 1 if dx >= 0 else -1
    if not distance:
        dx, distance = side, 1
    set_word(ram, base + BODY_X, (center[0] + dx * reach // distance) % ARENA_WIDTH * SUB)
    set_word(ram, base + BODY_Y, max(0, center[1] + dy * reach // distance + BODY_MIDDLE) * SUB)
    set_velocity(ram, base, side * BUMP, BUMP_LIFT if dy > 0 else -BUMP_LIFT)
    return True


def toll(ram: bytearray, center: tuple[int, int]) -> None:
    for base in bodies(ram):
        dx, dy = gap(ram, base, center)
        distance = isqrt(dx * dx + dy * dy)
        if base == HERO and distance < STUN_REACH:
            ram[STUN] = STUN_FRAMES
            set_velocity(ram, HERO, (1 if dx >= 0 else -1) * TOLL_SHOVE, TOLL_SHOVE)
        elif base != HERO and distance < TOLL_REACH:
            daze(ram, base, DAZE_FRAMES)


def ring_bell(ram: bytearray, arena: Arena) -> int:
    if arena.piece != BELL:
        return 0
    time = word(ram, CLOCK)
    center = bell_center(time)
    bumped = [bump(ram, base, center) for base in bodies(ram)]
    events = CLANG if bumped[0] else 0
    if time % TOLL_PERIOD == 0:
        toll(ram, center)
        events |= TOLL
    return events
