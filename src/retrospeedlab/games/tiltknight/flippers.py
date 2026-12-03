from retrospeedlab.games.shared.pad import LEFT, A
from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.tiltknight.ball import Ball
from retrospeedlab.games.tiltknight.codes import FLIP, WALL
from retrospeedlab.games.tiltknight.effects import signal
from retrospeedlab.games.tiltknight.geometry import Point, Solid, nearest
from retrospeedlab.games.tiltknight.layout import LEFT_ANGLE, RIGHT_ANGLE
from retrospeedlab.games.tiltknight.tuning import (
    BALL_RADIUS,
    DOWN_STEPS,
    FLIP_BASE,
    FLIP_GAIN,
    FLIPPER_BOUNCE,
    FLIPPER_LENGTH,
    FLIPPER_RADIUS,
    FLIPPER_Y,
    LEFT_PIVOT,
    RIGHT_PIVOT,
    SUB,
    UNIT,
    UP_STEPS,
)

DIRECTIONS = (
    (887, 512),
    (928, 433),
    (962, 350),
    (989, 265),
    (1008, 178),
    (1020, 89),
    (1024, 0),
    (1020, -89),
    (1008, -178),
    (989, -265),
    (962, -350),
    (928, -433),
    (887, -512),
)
TOP_ANGLE = len(DIRECTIONS) - 1
SIDES = ((LEFT_PIVOT, 1, LEFT_ANGLE, LEFT), (RIGHT_PIVOT, -1, RIGHT_ANGLE, A))
REACH = (BALL_RADIUS + FLIPPER_RADIUS) * SUB
LENGTH = FLIPPER_LENGTH * SUB


def flipper_solid(pivot: int, facing: int, angle: int) -> Solid:
    ux, uy = DIRECTIONS[angle]
    return WALL, 0, pivot * SUB, FLIPPER_Y * SUB, ux * facing, uy, LENGTH, REACH


SOLIDS = tuple(
    tuple(flipper_solid(pivot, facing, angle) for angle in range(len(DIRECTIONS))) for pivot, facing, *_ in SIDES
)


def tip(side: int, angle: int) -> Point:
    pivot, facing = SIDES[side][0], SIDES[side][1]
    ux, uy = DIRECTIONS[angle]
    return pivot + ux * facing * FLIPPER_LENGTH // UNIT, FLIPPER_Y + uy * FLIPPER_LENGTH // UNIT


def angles(ram: Memory) -> tuple[int, int]:
    return ram[LEFT_ANGLE], ram[RIGHT_ANGLE]


def touch_flipper(ball: Ball, solid: Solid, swinging: bool) -> bool:
    x, y, along = nearest(ball.x, ball.y, solid)
    normal = ball.push((x, y), REACH)
    if normal is None:
        return False
    if swinging and normal[1] < 0:
        ball.launch(normal, FLIP_BASE + along // SUB * FLIP_GAIN)
    else:
        ball.rebound(normal, FLIPPER_BOUNCE)
    return True


def swing(ram: bytearray, ball: Ball, held: int, locked: bool) -> None:
    for side, (_, _, address, button) in enumerate(SIDES):
        angle = ram[address]
        if held & button and not locked:
            if angle == 0:
                signal(ram, FLIP)
            for step in range(angle + 1, min(TOP_ANGLE, angle + UP_STEPS) + 1):
                touch_flipper(ball, SOLIDS[side][step], True)
            ram[address] = min(TOP_ANGLE, angle + UP_STEPS)
        else:
            ram[address] = max(0, angle - DOWN_STEPS)


def rest_on_flippers(ram: Memory, ball: Ball) -> None:
    for side, (_, _, address, _) in enumerate(SIDES):
        touch_flipper(ball, SOLIDS[side][ram[address]], False)
