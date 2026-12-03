from retrospeedlab.games.saltskid.codes import BRINE, CHARGE, DUNE, FIRE, LEVEL_POPUP, SAND
from retrospeedlab.games.saltskid.effects import popup, signal
from retrospeedlab.games.saltskid.layout import SAILS_FIRED
from retrospeedlab.games.saltskid.skiff import Skiff, sail_level
from retrospeedlab.games.saltskid.trig import TURN, cosine, wrapped
from retrospeedlab.games.saltskid.tuning import (
    ACCEL,
    BOOST_ACCEL,
    BOOST_FRAMES,
    BOOST_KICK,
    BOOST_TOP,
    BRINE_FOLLOW,
    CHARGE_LEVELS,
    CHARGE_SHIFT,
    CHARGE_SPEED,
    COAST_DRAG,
    DRIFT_CARRY_SHIFT,
    DRIFT_MIN_SPEED,
    DRIFT_SLIPS,
    DRIFT_TOP,
    DRIFT_TURN,
    DUNE_TOP,
    GRIP_FOLLOW,
    GRIP_TURN_LOSS,
    GRIP_TURN_SLOW,
    MAX_SLIP,
    OVERSPEED_SHIFT,
    ROUGH_SHIFT,
    SAND_TOP,
    SLIP_MIN,
    TOP_SPEED,
    WIND_GAIN,
)
from retrospeedlab.games.shared.pad import LEFT, RIGHT, A, B
from retrospeedlab.games.shared.ram import set_word, word

ROUGH = {SAND: SAND_TOP, DUNE: DUNE_TOP}
CHARGE_LIMIT = CHARGE_LEVELS[-1]
RIGHT_DRIFT, LEFT_DRIFT = 1, 2
WIND_SHIFT = 8


def wind_push(heading: int, wind_angle: int, wind_power: int) -> int:
    return wind_power * cosine(heading - wind_angle) * WIND_GAIN >> WIND_SHIFT


def drift_side(skiff: Skiff) -> int:
    return 1 if skiff.drifting == RIGHT_DRIFT else -1


def grip(skiff: Skiff, turning: int, kind: int) -> None:
    turn = GRIP_TURN_SLOW - GRIP_TURN_LOSS * min(skiff.speed, TOP_SPEED) // TOP_SPEED
    skiff.heading = (skiff.heading + turning * turn) % TURN
    follow = BRINE_FOLLOW if kind == BRINE else GRIP_FOLLOW
    skiff.travel = (skiff.travel + max(-follow, min(follow, skiff.slip))) % TURN
    if abs(skiff.slip) > MAX_SLIP:
        skiff.heading = (skiff.travel + (MAX_SLIP if skiff.slip > 0 else -MAX_SLIP)) % TURN


def drift(skiff: Skiff, turning: int) -> None:
    side = drift_side(skiff)
    target = DRIFT_SLIPS[turning * side + 1]
    change = max(-DRIFT_TURN, min(DRIFT_TURN, target - skiff.slip * side))
    skiff.heading = (skiff.heading + change * side) % TURN
    skiff.travel = (skiff.travel + side * (max(0, skiff.slip * side) >> DRIFT_CARRY_SHIFT)) % TURN


def steer(skiff: Skiff, held: int, kind: int) -> None:
    turning = bool(held & RIGHT) - bool(held & LEFT)
    if not held & B or skiff.speed < DRIFT_MIN_SPEED:
        skiff.drifting = 0
    elif not skiff.drifting and turning:
        skiff.drifting = RIGHT_DRIFT if turning > 0 else LEFT_DRIFT
    if skiff.drifting:
        drift(skiff, turning)
    else:
        grip(skiff, turning, kind)


def top_speed(skiff: Skiff, kind: int, wind: int) -> int:
    if kind in ROUGH:
        return ROUGH[kind] + wind
    if skiff.boost:
        return BOOST_TOP + wind
    return (DRIFT_TOP if skiff.drifting else TOP_SPEED) + wind


def throttle(skiff: Skiff, held: int, kind: int, wind: int) -> None:
    top = top_speed(skiff, kind, wind)
    if skiff.speed > top:
        shift = ROUGH_SHIFT if kind in ROUGH else OVERSPEED_SHIFT
        skiff.speed -= ((skiff.speed - top) >> shift) + 1
    elif skiff.boost:
        skiff.speed = min(top, skiff.speed + BOOST_ACCEL)
    elif held & A:
        skiff.speed = min(top, skiff.speed + ACCEL)
    else:
        skiff.speed = max(0, skiff.speed - COAST_DRAG)
    skiff.boost = max(0, skiff.boost - 1)


def fill_sail(ram: bytearray, skiff: Skiff, kind: int) -> None:
    slip = abs(wrapped(skiff.heading - skiff.travel))
    if skiff.drifting and slip >= SLIP_MIN and skiff.speed >= CHARGE_SPEED and kind not in ROUGH:
        skiff.charge = min(CHARGE_LIMIT, skiff.charge + (slip >> CHARGE_SHIFT))
    level = sail_level(skiff.charge)
    if level > skiff.sail:
        signal(ram, CHARGE)
        popup(ram, LEVEL_POPUP, level)
    skiff.sail = level


def fire_sail(ram: bytearray, skiff: Skiff) -> None:
    level = sail_level(skiff.charge)
    skiff.charge, skiff.sail = 0, 0
    if not level:
        return
    skiff.boost = max(skiff.boost, BOOST_FRAMES[level])
    skiff.speed += BOOST_KICK[level]
    skiff.travel = skiff.heading
    set_word(ram, SAILS_FIRED, min(0xFFFF, word(ram, SAILS_FIRED) + 1))
    signal(ram, FIRE)
