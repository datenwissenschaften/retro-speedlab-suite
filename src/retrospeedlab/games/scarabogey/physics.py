from retrospeedlab.games.scarabogey.ball import Ball
from retrospeedlab.games.scarabogey.codes import (
    BOING,
    GROUND_SOLID,
    HEDGE,
    LAND,
    RATTLE,
    SAND,
    SLOPE_DOWN,
    SLOPE_LEFT,
    SLOPE_RIGHT,
    SLOPE_UP,
    SLOPES,
    SOLID,
    TOCK,
    WATER,
)
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.trig import scaled
from retrospeedlab.games.scarabogey.tuning import (
    AIR_DRAG_SHIFT,
    BALL_REACH,
    BOING_FRAMES,
    BOING_SPEED,
    CUP_RADIUS,
    CUP_SPEED,
    GRASS_DRAG_SHIFT,
    GRASS_FRICTION,
    HEDGE_KEEP,
    RATTLE_KEEP,
    ROLL_LIMIT,
    SAND_DRAG_SHIFT,
    SAND_FRICTION,
    SLOPE_PUSH,
    STOP_SPEED,
    SUBPIXEL_SHIFT,
    SUBSTEP,
    WALL_KEEP,
)

ROLLING, STOPPED, SANK, DROWNED = range(4)
PUSHES = {SLOPE_UP: (0, -1), SLOPE_DOWN: (0, 1), SLOPE_LEFT: (-1, 0), SLOPE_RIGHT: (1, 0)}
NOTHING = -1
BYTE = 0xFF


def corners(x: int, y: int) -> tuple[tuple[int, int], ...]:
    left, right = (x - BALL_REACH) >> SUBPIXEL_SHIFT, (x + BALL_REACH) >> SUBPIXEL_SHIFT
    top, bottom = (y - BALL_REACH) >> SUBPIXEL_SHIFT, (y + BALL_REACH) >> SUBPIXEL_SHIFT
    return (left, top), (right, top), (left, bottom), (right, bottom)


def blocker(hole: Hole, x: int, y: int, solid: frozenset[int]) -> int:
    for px, py in corners(x, y):
        kind = hole.kind_at(px, py)
        if kind in solid:
            return kind
    return NOTHING


def overlaps(hole: Hole, ball: Ball, kind: int) -> bool:
    return any(hole.kind_at(px, py) == kind for px, py in corners(ball.x, ball.y))


def slow(ball: Ball, friction: int, shift: int) -> None:
    speed = ball.speed()
    if not speed:
        return
    left = speed - friction - (speed >> shift)
    if left <= 0:
        ball.vx = ball.vy = 0
        return
    ball.vx, ball.vy = scaled(ball.vx, left, speed), scaled(ball.vy, left, speed)


def bounced(velocity: int, kind: int) -> int:
    keep = HEDGE_KEEP if kind == HEDGE else WALL_KEEP
    return -scaled(velocity, *keep)


def travel(hole: Hole, ball: Ball, solid: frozenset[int]) -> int:
    steps = max(abs(ball.vx), abs(ball.vy)) // SUBSTEP + 1
    signs, hits = [1, 1], [NOTHING, NOTHING]
    for index in range(steps):
        dx = ball.vx * (index + 1) // steps - ball.vx * index // steps
        dy = ball.vy * (index + 1) // steps - ball.vy * index // steps
        hit = blocker(hole, ball.x + dx * signs[0], ball.y, solid)
        if hit == NOTHING:
            ball.x += dx * signs[0]
        else:
            signs[0], hits[0] = -signs[0], hit
        hit = blocker(hole, ball.x, ball.y + dy * signs[1], solid)
        if hit == NOTHING:
            ball.y += dy * signs[1]
        else:
            signs[1], hits[1] = -signs[1], hit
    ball.odometer = (ball.odometer + steps) & BYTE
    if hits[0] != NOTHING:
        ball.vx = bounced(ball.vx * -signs[0], hits[0])
    if hits[1] != NOTHING:
        ball.vy = bounced(ball.vy * -signs[1], hits[1])
    struck = (hits[0] != NOTHING) + (hits[1] != NOTHING)
    ball.bounces = min(BYTE, ball.bounces + struck)
    return TOCK if struck else 0


def boing(ball: Ball) -> None:
    speed = ball.speed()
    target = max(speed // 2, BOING_SPEED)
    ball.vx, ball.vy = scaled(ball.vx, target, speed), scaled(ball.vy, target, speed)
    ball.air = BOING_FRAMES


def fly(hole: Hole, ball: Ball) -> int:
    slow(ball, 0, AIR_DRAG_SHIFT)
    events = travel(hole, ball, SOLID)
    ball.air -= 1
    if ball.air:
        return events
    if overlaps(hole, ball, HEDGE) and ball.timer < ROLL_LIMIT and ball.speed():
        boing(ball)
        return events | BOING
    return events | LAND


def push(hole: Hole, ball: Ball) -> None:
    kind = hole.kind_at(ball.px, ball.py)
    if kind == SAND:
        slow(ball, SAND_FRICTION, SAND_DRAG_SHIFT)
    else:
        slow(ball, GRASS_FRICTION, GRASS_DRAG_SHIFT)
    if kind in PUSHES:
        ball.vx += PUSHES[kind][0] * SLOPE_PUSH
        ball.vy += PUSHES[kind][1] * SLOPE_PUSH


def cup_outcome(hole: Hole, ball: Ball) -> tuple[int, int]:
    cup_x, cup_y = hole.centre(hole.cup)
    dx, dy = ball.x - cup_x, ball.y - cup_y
    if dx * dx + dy * dy > CUP_RADIUS * CUP_RADIUS:
        return ROLLING, 0
    if ball.speed() <= CUP_SPEED:
        ball.x, ball.y, ball.vx, ball.vy = cup_x, cup_y, 0, 0
        return SANK, 0
    ball.vx, ball.vy = scaled(ball.vx, *RATTLE_KEEP), scaled(ball.vy, *RATTLE_KEEP)
    return ROLLING, RATTLE


def settle(hole: Hole, ball: Ball, pinned: bool) -> tuple[int, int]:
    kind = hole.kind_at(ball.px, ball.py)
    if kind == WATER:
        return DROWNED, 0
    outcome, events = cup_outcome(hole, ball)
    if outcome != ROLLING:
        return outcome, events
    if ball.timer >= ROLL_LIMIT or (ball.speed() < STOP_SPEED and (pinned or kind not in SLOPES)):
        ball.vx = ball.vy = 0
        return STOPPED, events
    return ROLLING, events


def roll(hole: Hole, ball: Ball) -> tuple[int, int]:
    ball.timer += 1
    if ball.air:
        return ROLLING, fly(hole, ball)
    push(hole, ball)
    events = travel(hole, ball, SOLID if overlaps(hole, ball, HEDGE) else GROUND_SOLID)
    outcome, more = settle(hole, ball, bool(events & TOCK))
    return outcome, events | more
