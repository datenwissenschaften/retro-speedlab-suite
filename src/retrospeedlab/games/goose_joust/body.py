from dataclasses import dataclass

from retrospeedlab.games.goose_joust.codes import FLAP, LAND
from retrospeedlab.games.goose_joust.layout import BODY_FACING, BODY_FLAP, BODY_GROUND, BODY_VX, BODY_VY, BODY_X, BODY_Y
from retrospeedlab.games.goose_joust.tuning import (
    AIR_DRAG_EVERY,
    ARENA_WIDTH,
    CEILING,
    FLAP_FRAMES,
    FOOTING,
    GRAVITY,
    HALF_WIDTH,
    MAX_FALL,
    MAX_RISE,
    RUN_ACCEL,
    RUN_FRICTION,
    SUB,
    WIDE,
)
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, word


@dataclass(slots=True, frozen=True)
class Ledge:
    left: int
    top: int
    width: int
    drift: int


@dataclass(slots=True, frozen=True)
class Gait:
    top_speed: int
    lift: int
    flap_push: int
    run_speed: int


def wrapped(dx: int) -> int:
    return (dx + HALF_WIDTH) % ARENA_WIDTH - HALF_WIDTH


def spot(ram: Memory, base: int) -> tuple[int, int]:
    return word(ram, base + BODY_X) // SUB, word(ram, base + BODY_Y) // SUB


def place(ram: bytearray, base: int, x: int, y: int) -> None:
    set_word(ram, base + BODY_X, x % ARENA_WIDTH * SUB)
    set_word(ram, base + BODY_Y, y * SUB)
    ram[base + BODY_VX], ram[base + BODY_VY], ram[base + BODY_GROUND], ram[base + BODY_FLAP] = 0, 0, 0, 0


def velocity(ram: Memory, base: int) -> tuple[int, int]:
    return signed_byte(ram, base + BODY_VX), signed_byte(ram, base + BODY_VY)


def set_velocity(ram: bytearray, base: int, vx: int, vy: int) -> None:
    set_byte(ram, base + BODY_VX, vx)
    set_byte(ram, base + BODY_VY, vy)


def on_ledge(ledge: Ledge, x: int) -> bool:
    offset = (x - ledge.left) % ARENA_WIDTH
    return offset < ledge.width + FOOTING or offset > ARENA_WIDTH - FOOTING


def landing(ledges: tuple[Ledge, ...], x: int, before: int, after: int) -> int:
    for index, ledge in enumerate(ledges):
        top = ledge.top * SUB
        if before <= top <= after and on_ledge(ledge, x):
            return index + 1
    return 0


def toward_zero(value: int, step: int) -> int:
    return max(0, value - step) if value > 0 else min(0, value + step)


def steer(vx: int, push: int, gait: Gait, grounded: bool, frame: int) -> int:
    if grounded:
        vx = vx + push * RUN_ACCEL if push else toward_zero(vx, RUN_FRICTION)
        return max(-gait.run_speed, min(gait.run_speed, vx))
    if push:
        vx += push
    elif frame % AIR_DRAG_EVERY == 0:
        vx = toward_zero(vx, 1)
    return max(-gait.top_speed, min(gait.top_speed, vx))


def stand(ram: bytearray, base: int, ledges: tuple[Ledge, ...]) -> bool:
    index = ram[base + BODY_GROUND]
    if not index or index > len(ledges):
        return False
    ledge = ledges[index - 1]
    x = word(ram, base + BODY_X) // SUB
    if not on_ledge(ledge, x):
        ram[base + BODY_GROUND] = 0
        return False
    set_word(ram, base + BODY_X, (word(ram, base + BODY_X) + ledge.drift * SUB) % WIDE)
    set_word(ram, base + BODY_Y, ledge.top * SUB)
    return True


def fly(ram: bytearray, base: int, vy: int) -> int:
    before = word(ram, base + BODY_Y)
    after = before + vy
    if after < CEILING * SUB:
        after, vy = CEILING * SUB, abs(vy) // 2
    set_word(ram, base + BODY_Y, after)
    set_byte(ram, base + BODY_VY, vy)
    return before


def move_body(
    ram: bytearray, base: int, push: int, flap: bool, gait: Gait, ledges: tuple[Ledge, ...], frame: int
) -> int:
    events = 0
    ram[base + BODY_FLAP] = max(0, ram[base + BODY_FLAP] - 1)
    grounded = stand(ram, base, ledges)
    vy = signed_byte(ram, base + BODY_VY)
    if flap:
        vy, grounded, events = max(-MAX_RISE, min(vy, 0) - gait.lift), False, FLAP
        ram[base + BODY_GROUND], ram[base + BODY_FLAP] = 0, FLAP_FRAMES
        set_byte(ram, base + BODY_VX, signed_byte(ram, base + BODY_VX) + push * gait.flap_push)
    if push:
        ram[base + BODY_FACING] = int(push < 0)
    set_byte(ram, base + BODY_VX, steer(signed_byte(ram, base + BODY_VX), push, gait, grounded, frame))
    set_word(ram, base + BODY_X, (word(ram, base + BODY_X) + signed_byte(ram, base + BODY_VX)) % WIDE)
    if grounded:
        set_byte(ram, base + BODY_VY, 0)
        return events
    vy = min(MAX_FALL, vy + GRAVITY)
    before = fly(ram, base, vy)
    if vy >= 0:
        index = landing(ledges, word(ram, base + BODY_X) // SUB, before, word(ram, base + BODY_Y))
        if index:
            ram[base + BODY_GROUND] = index
            set_word(ram, base + BODY_Y, ledges[index - 1].top * SUB)
            set_byte(ram, base + BODY_VY, 0)
            events |= LAND
    return events
