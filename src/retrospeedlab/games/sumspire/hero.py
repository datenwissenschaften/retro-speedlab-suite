from retrospeedlab.games.shared.pad import LEFT, RIGHT, A, B
from retrospeedlab.games.sumspire.codes import BIGGER, DUST, GROW, HUGE, JUMP, LARGE, LUNGE, MEDIUM, RING, SMALL
from retrospeedlab.games.sumspire.effects import banner, flash, signal, spark
from retrospeedlab.games.sumspire.feast import power_of
from retrospeedlab.games.sumspire.floors import Floor, Tower
from retrospeedlab.games.sumspire.glub import LEFT_FACING, Glub
from retrospeedlab.games.sumspire.harm import hurt
from retrospeedlab.games.sumspire.motion import fall, move_horizontally, move_vertically, settle, steer
from retrospeedlab.games.sumspire.terrain import box_walled, spiked
from retrospeedlab.games.sumspire.tuning import BODY_SIZES, JUMP_BUFFER_FRAMES, JUMP_SPEEDS, LUNGE_FRAMES, LUNGE_SPEED

GROW_NUDGES = tuple(sign * step for step in range(13) for sign in ((1,) if step == 0 else (-1, 1)))
SPIKE_INSET = 2
SPIKE_VALUE = 0
RING_OFFSETS = ((-12, -8), (8, -8), (-12, 8), (8, 8), (-2, -14), (-2, 14))


def size_for(tower: Tower, power: int) -> int:
    medium, large = tower.growth
    return LARGE if power >= large else MEDIUM if power >= medium else SMALL


def start_lunge(ram: bytearray, glub: Glub, direction: int) -> None:
    if direction:
        glub.facing = LEFT_FACING if direction < 0 else 0
    glub.lunge_timer, glub.lunge_ready = LUNGE_FRAMES, 0
    signal(ram, LUNGE)
    spark(ram, glub.center_x - 4, glub.bottom - 6, DUST)


def jump(ram: bytearray, glub: Glub) -> None:
    glub.vy, glub.lunge_timer = -JUMP_SPEEDS[glub.size], 0
    glub.grounded = glub.coyote = glub.jump_buffer = 0
    signal(ram, JUMP)


def control(ram: bytearray, glub: Glub, held: int, pressed: int) -> None:
    glub.invulnerable = max(0, glub.invulnerable - 1)
    glub.gulp = max(0, glub.gulp - 1)
    glub.jump_buffer = JUMP_BUFFER_FRAMES if pressed & A else max(0, glub.jump_buffer - 1)
    glub.coyote = max(0, glub.coyote - 1)
    direction = bool(held & RIGHT) - bool(held & LEFT)
    if pressed & B and glub.lunge_ready and not glub.lunge_timer:
        start_lunge(ram, glub, direction)
    if glub.lunge_timer:
        glub.lunge_timer -= 1
        glub.vx, glub.vy = glub.direction * LUNGE_SPEED, 0
    else:
        steer(glub, direction)
        fall(glub, bool(held & A))
    if glub.jump_buffer and (glub.grounded or glub.coyote):
        jump(ram, glub)


def fitted(ram: bytearray, floor: Floor, glub: Glub, size: int) -> tuple[int, int] | None:
    width, height = BODY_SIZES[size]
    top = glub.bottom - height + 1
    for nudge in GROW_NUDGES:
        left = glub.center_x - width // 2 + nudge
        if not box_walled(ram, floor, (left, top, left + width - 1, glub.bottom)):
            return left, top
    return None


def grow(ram: bytearray, floor: Floor, tower: Tower, glub: Glub) -> None:
    size = size_for(tower, power_of(ram))
    if size <= glub.size:
        return
    spot = fitted(ram, floor, glub, size)
    if spot is None:
        return
    glub.size = size
    glub.place(*spot)
    banner(ram, HUGE if size == LARGE else BIGGER)
    signal(ram, GROW)
    flash(ram)
    for offset_x, offset_y in RING_OFFSETS:
        spark(ram, glub.center_x + offset_x, glub.center_y + offset_y, RING)


def update_hero(ram: bytearray, floor: Floor, tower: Tower, glub: Glub, held: int, pressed: int) -> None:
    control(ram, glub, held, pressed)
    move_horizontally(ram, floor, glub)
    move_vertically(ram, floor, glub)
    settle(ram, floor, glub)
    grow(ram, floor, tower, glub)
    inner = (glub.left + SPIKE_INSET, glub.top + SPIKE_INSET, glub.right - SPIKE_INSET, glub.bottom)
    if spiked(ram, floor, inner):
        hurt(ram, glub, glub.center_x + glub.direction, SPIKE_VALUE)
