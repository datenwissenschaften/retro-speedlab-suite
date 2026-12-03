from retrospeedlab.games.comet_courier.codes import DASH, DUST, JUMP, KICK, SPRING
from retrospeedlab.games.comet_courier.effects import signal, spark
from retrospeedlab.games.comet_courier.pip import LEFT_FACING, PIXEL_SHIFT, Pip
from retrospeedlab.games.comet_courier.stages import SPRING as SPRING_TILE
from retrospeedlab.games.comet_courier.stages import Stage
from retrospeedlab.games.comet_courier.terrain import blocks, kind_under, solid_column, solid_row
from retrospeedlab.games.comet_courier.tuning import (
    AIR_ACCEL,
    AIR_DRAG,
    BUNNY_HOP_FRAMES,
    COYOTE_FRAMES,
    DASH_DIAGONAL,
    DASH_END_RISE,
    DASH_FRAMES,
    DASH_SPEED,
    GRAVITY,
    GRAVITY_HELD,
    GROUND_ACCEL,
    GROUND_FRICTION,
    JUMP_SPEED,
    MAX_FALL,
    OVERSPEED_DRAG,
    PLAYER_HEIGHT,
    PLAYER_WIDTH,
    RUN_SPEED,
    SPRING_RISE,
    TILE,
    TURN_ACCEL,
    WALL_KICK_RISE,
    WALL_KICK_SPEED,
)

NO_WALL, WALL_LEFT, WALL_RIGHT = 0, 1, 2


def toward(value: int, target: int, step: int) -> int:
    return min(value + step, target) if value < target else max(value - step, target)


def sign(value: int) -> int:
    return (value > 0) - (value < 0)


def steer(pip: Pip, direction: int) -> None:
    dragging = pip.grounded and pip.ground_frames >= BUNNY_HOP_FRAMES
    if not direction:
        pip.vx = toward(pip.vx, 0, GROUND_FRICTION if dragging else AIR_DRAG)
        return
    pip.facing = LEFT_FACING if direction < 0 else 0
    target = direction * RUN_SPEED
    if sign(pip.vx) == -direction:
        pip.vx = toward(pip.vx, target, TURN_ACCEL)
    elif abs(pip.vx) < RUN_SPEED:
        pip.vx = toward(pip.vx, target, GROUND_ACCEL if pip.grounded else AIR_ACCEL)
    elif dragging:
        pip.vx = toward(pip.vx, target, OVERSPEED_DRAG)


def fall(pip: Pip, holding_jump: bool) -> None:
    pull = GRAVITY_HELD if holding_jump and pip.vy < 0 else GRAVITY
    pip.vy = min(MAX_FALL, pip.vy + pull)


def dash_vector(pip: Pip, direction: int, vertical: int) -> tuple[int, int]:
    if not vertical:
        return (direction or pip.direction) * DASH_SPEED, 0
    if not direction:
        return 0, vertical * DASH_SPEED
    return direction * DASH_DIAGONAL, vertical * DASH_DIAGONAL


def start_dash(ram: bytearray, pip: Pip, direction: int, vertical: int) -> None:
    pip.dash_vx, pip.dash_vy = dash_vector(pip, direction, 0 if pip.grounded and vertical > 0 else vertical)
    pip.dash_timer, pip.dash_ready = DASH_FRAMES, 0
    signal(ram, DASH)
    spark(ram, pip.left, pip.top + 4, DUST)


def dash_frame(pip: Pip) -> None:
    pip.dash_timer -= 1
    pip.vx, pip.vy = pip.dash_vx, pip.dash_vy
    if not pip.dash_timer and pip.dash_vy < 0:
        pip.vy = DASH_END_RISE


def jump(ram: bytearray, pip: Pip) -> None:
    pip.vy, pip.dash_timer = -JUMP_SPEED, 0
    pip.grounded = pip.coyote = pip.jump_buffer = 0
    signal(ram, JUMP)


def wall_kick(ram: bytearray, pip: Pip) -> None:
    away = 1 if pip.wall == WALL_LEFT else -1
    pip.vx, pip.vy, pip.dash_timer, pip.jump_buffer = away * WALL_KICK_SPEED, WALL_KICK_RISE, 0, 0
    pip.facing = 0 if away > 0 else LEFT_FACING
    signal(ram, KICK)
    spark(ram, pip.left if away > 0 else pip.right - 6, pip.top + 6, DUST)


def try_jump(ram: bytearray, pip: Pip) -> None:
    if not pip.jump_buffer:
        return
    if pip.grounded or pip.coyote:
        jump(ram, pip)
    elif pip.wall != NO_WALL:
        wall_kick(ram, pip)


def move_horizontally(ram: bytearray, stage: Stage, pip: Pip) -> bool:
    pip.x = max(0, pip.x + pip.vx)
    if not pip.vx:
        return False
    edge = pip.right if pip.vx > 0 else pip.left
    if not solid_column(ram, stage, edge >> 4, pip.top, pip.bottom, pip.blazing):
        return False
    column = edge >> 4
    pip.x = (column * TILE - PLAYER_WIDTH if pip.vx > 0 else (column + 1) * TILE) << PIXEL_SHIFT
    pip.vx = 0
    return True


def move_vertically(ram: bytearray, stage: Stage, pip: Pip) -> None:
    pip.y += pip.vy
    if not pip.vy:
        return
    edge = pip.bottom if pip.vy > 0 else pip.top
    if not solid_row(ram, stage, edge >> 4, pip.left, pip.right, pip.blazing):
        return
    row = edge >> 4
    pip.y = (row * TILE - PLAYER_HEIGHT if pip.vy > 0 else (row + 1) * TILE) << PIXEL_SHIFT
    landing = pip.vy > 0
    pip.vy = 0
    if landing and SPRING_TILE in (kind_under(ram, stage, pip.left, edge), kind_under(ram, stage, pip.right, edge)):
        bounce_spring(ram, pip)


def bounce_spring(ram: bytearray, pip: Pip) -> None:
    pip.vy, pip.dash_ready, pip.dash_timer = SPRING_RISE, 1, 0
    signal(ram, SPRING)


def settle(ram: bytearray, stage: Stage, pip: Pip) -> None:
    below = pip.bottom + 1
    standing = pip.vy >= 0 and (blocks(ram, stage, pip.left, below) or blocks(ram, stage, pip.right, below))
    if standing:
        pip.ground_frames = pip.ground_frames + 1 if pip.grounded else 0
        pip.grounded, pip.coyote = 1, COYOTE_FRAMES
        pip.dash_ready = pip.dash_ready or not pip.dash_timer
    else:
        pip.grounded, pip.ground_frames = 0, 0
    middle = pip.top + PLAYER_HEIGHT // 2
    touching_left = blocks(ram, stage, pip.left - 1, middle)
    touching_right = blocks(ram, stage, pip.right + 1, middle)
    pip.wall = NO_WALL if standing else WALL_LEFT if touching_left else WALL_RIGHT if touching_right else NO_WALL
