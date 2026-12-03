from dataclasses import dataclass

from retrospeedlab.games.hailward.codes import DENY, FLARE, READY_BANNER
from retrospeedlab.games.hailward.effects import banner, shake, signal
from retrospeedlab.games.hailward.layout import AIM, CHARGE, FLASH, FLASHES, FOCUS, SWING
from retrospeedlab.games.hailward.trig import UNIT, direction
from retrospeedlab.games.hailward.tuning import (
    AIM_MAX,
    AIM_MIN,
    CHARGE_FULL,
    FLASH_DAMAGE,
    FLASH_FRAMES,
    FLASH_SPREAD,
    FOCUS_STEPS,
    HEATS,
    LANTERN_X,
    LANTERN_Y,
    SPREADS,
    SWING_ACCEL,
    SWING_BRAKE,
    SWING_FOCUSED,
    SWING_MAX,
)
from retrospeedlab.games.shared.pad import DOWN, UP, A, B
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, signed_word, word

WORD_LIMIT = 0xFFFF
FLARE_SHAKE = 6


@dataclass(slots=True, frozen=True)
class Beam:
    dx: int
    dy: int
    spread: int
    heat: int


def aim(ram: Memory) -> int:
    return signed_word(ram, AIM)


def beam_of(ram: Memory) -> Beam:
    dx, dy = direction(aim(ram))
    return Beam(dx, dy, SPREADS[ram[FOCUS]], HEATS[ram[FOCUS]])


def flare_of(ram: Memory) -> Beam:
    dx, dy = direction(aim(ram))
    return Beam(dx, dy, FLASH_SPREAD, FLASH_DAMAGE)


def covers(beam: Beam, x: int, y: int, radius: int) -> bool:
    rx, ry = x - LANTERN_X, y - LANTERN_Y
    along = rx * beam.dx + ry * beam.dy
    if along <= 0:
        return False
    return abs(rx * beam.dy - ry * beam.dx) <= along * beam.spread // UNIT + radius * UNIT


def charged(ram: Memory) -> bool:
    return ram[CHARGE] >= CHARGE_FULL


def gain_charge(ram: bytearray, amount: int) -> None:
    was = charged(ram)
    ram[CHARGE] = min(CHARGE_FULL, ram[CHARGE] + amount)
    if charged(ram) and not was:
        banner(ram, READY_BANNER, 0)


def swing_limit(focus: int) -> int:
    return SWING_MAX - (SWING_MAX - SWING_FOCUSED) * focus // FOCUS_STEPS


def toward(value: int, target: int, step: int) -> int:
    return min(target, value + step) if value < target else max(target, value - step)


def update_aim(ram: bytearray, held: int) -> None:
    turn = int(bool(held & DOWN)) - int(bool(held & UP))
    limit = swing_limit(ram[FOCUS])
    swing = toward(signed_byte(ram, SWING), turn * limit, SWING_ACCEL if turn else SWING_BRAKE)
    angle = aim(ram) + swing
    if not AIM_MIN <= angle <= AIM_MAX:
        angle, swing = max(AIM_MIN, min(AIM_MAX, angle)), 0
    set_word(ram, AIM, angle & WORD_LIMIT)
    set_byte(ram, SWING, swing)


def flare(ram: bytearray) -> None:
    ram[CHARGE], ram[FLASH] = 0, FLASH_FRAMES
    set_word(ram, FLASHES, min(WORD_LIMIT, word(ram, FLASHES) + 1))
    signal(ram, FLARE)
    shake(ram, FLARE_SHAKE)


def update_beam(ram: bytearray, held: int, pressed: int) -> bool:
    ram[FOCUS] = min(FOCUS_STEPS, ram[FOCUS] + 1) if held & A else max(0, ram[FOCUS] - 1)
    ram[FLASH] = max(0, ram[FLASH] - 1)
    update_aim(ram, held)
    if not pressed & B:
        return False
    if not charged(ram):
        signal(ram, DENY)
        return False
    flare(ram)
    return True
