from retrospeedlab.games.sumspire.codes import CRUMB, CRUMBLE, DUST, LARGE, SPRING
from retrospeedlab.games.sumspire.effects import shake, signal, spark
from retrospeedlab.games.sumspire.floors import CRUMBLE as CRUMBLE_TILE
from retrospeedlab.games.sumspire.floors import LEDGE, Floor
from retrospeedlab.games.sumspire.floors import SPRING as SPRING_TILE
from retrospeedlab.games.sumspire.glub import LEFT_FACING, PIXEL_SHIFT, Glub
from retrospeedlab.games.sumspire.terrain import FLOORS, WALLS, columns, crumble, kind_at, rows
from retrospeedlab.games.sumspire.tuning import (
    AIR_ACCEL,
    AIR_DRAG,
    COYOTE_FRAMES,
    GRAVITY,
    GRAVITY_HELD,
    GROUND_ACCEL,
    GROUND_FRICTION,
    MAX_FALL,
    OVERSPEED_AIR_DRAG,
    OVERSPEED_DRAG,
    RUN_SPEEDS,
    SPRING_RISE,
    TILE,
    TURN_ACCEL,
)

TILE_SHIFT = 4
TILE_MASK = TILE - 1
CRUMBLE_SHAKE = 8
HARD_LANDING = 0x300


def toward(value: int, target: int, step: int) -> int:
    return min(value + step, target) if value < target else max(value - step, target)


def sign(value: int) -> int:
    return (value > 0) - (value < 0)


def steer(glub: Glub, direction: int) -> None:
    if not direction:
        glub.vx = toward(glub.vx, 0, GROUND_FRICTION if glub.grounded else AIR_DRAG)
        return
    glub.facing = LEFT_FACING if direction < 0 else 0
    speed = RUN_SPEEDS[glub.size]
    target = direction * speed
    if sign(glub.vx) == -direction:
        glub.vx = toward(glub.vx, target, TURN_ACCEL)
    elif abs(glub.vx) <= speed:
        glub.vx = toward(glub.vx, target, GROUND_ACCEL if glub.grounded else AIR_ACCEL)
    else:
        glub.vx = toward(glub.vx, target, OVERSPEED_DRAG if glub.grounded else OVERSPEED_AIR_DRAG)


def fall(glub: Glub, holding_jump: bool) -> None:
    floaty = glub.vy < 0 and (holding_jump or glub.sprung)
    glub.vy = min(MAX_FALL, glub.vy + (GRAVITY_HELD if floaty else GRAVITY))
    if glub.vy >= 0:
        glub.sprung = 0


def move_horizontally(ram: bytearray, floor: Floor, glub: Glub) -> None:
    glub.x = max(0, glub.x + glub.vx)
    if not glub.vx:
        return
    column = (glub.right if glub.vx > 0 else glub.left) >> TILE_SHIFT
    if not any(kind_at(ram, floor, column, row) in WALLS for row in rows(glub.top, glub.bottom)):
        return
    left = column * TILE - glub.width if glub.vx > 0 else (column + 1) * TILE
    glub.x, glub.vx = left << PIXEL_SHIFT, 0


def break_crumbles(ram: bytearray, floor: Floor, glub: Glub, row: int) -> None:
    for column in columns(glub.left, glub.right):
        if kind_at(ram, floor, column, row) != CRUMBLE_TILE:
            continue
        crumble(ram, floor, column, row)
        for corner in range(0, TILE, TILE // 2):
            spark(ram, column * TILE + corner, row * TILE + corner, CRUMB)
    signal(ram, CRUMBLE)
    shake(ram, CRUMBLE_SHAKE)


def stops_fall(kind: int, previous_bottom: int, row: int) -> bool:
    return kind in WALLS or (kind == LEDGE and previous_bottom < row * TILE)


def landing_kinds(ram: bytearray, floor: Floor, glub: Glub, row: int) -> list[int]:
    return [kind_at(ram, floor, column, row) for column in columns(glub.left, glub.right)]


def land(ram: bytearray, floor: Floor, glub: Glub, previous_bottom: int) -> None:
    row = glub.bottom >> TILE_SHIFT
    kinds = landing_kinds(ram, floor, glub, row)
    if glub.size == LARGE and CRUMBLE_TILE in kinds and previous_bottom < row * TILE:
        break_crumbles(ram, floor, glub, row)
        kinds = landing_kinds(ram, floor, glub, row)
    if not any(stops_fall(kind, previous_bottom, row) for kind in kinds):
        return
    if glub.vy >= HARD_LANDING:
        spark(ram, glub.center_x - 4, glub.bottom - 6, DUST)
    glub.y, glub.vy = (row * TILE - glub.height) << PIXEL_SHIFT, 0
    if SPRING_TILE in kinds:
        glub.vy, glub.sprung, glub.lunge_ready, glub.lunge_timer = -SPRING_RISE, 1, 1, 0
        signal(ram, SPRING)


def bump_head(ram: bytearray, floor: Floor, glub: Glub) -> None:
    row = glub.top >> TILE_SHIFT
    if any(kind_at(ram, floor, column, row) in WALLS for column in columns(glub.left, glub.right)):
        glub.y, glub.vy = ((row + 1) * TILE) << PIXEL_SHIFT, 0


def move_vertically(ram: bytearray, floor: Floor, glub: Glub) -> None:
    previous_bottom = glub.bottom
    glub.y += glub.vy
    if glub.vy > 0:
        land(ram, floor, glub, previous_bottom)
    elif glub.vy < 0:
        bump_head(ram, floor, glub)


def settle(ram: bytearray, floor: Floor, glub: Glub) -> None:
    below = glub.bottom + 1
    standing = (
        glub.vy >= 0
        and not below & TILE_MASK
        and any(kind_at(ram, floor, column, below >> TILE_SHIFT) in FLOORS for column in columns(glub.left, glub.right))
    )
    if not standing:
        glub.grounded, glub.ground_frames = 0, 0
        return
    if not glub.grounded:
        glub.lunge_ready = 1
    glub.ground_frames = glub.ground_frames + 1 if glub.grounded else 0
    glub.grounded, glub.coyote = 1, COYOTE_FRAMES
