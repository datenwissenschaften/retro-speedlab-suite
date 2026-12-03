from retrospeedlab.games.cinderhook.codes import JUMP, LAND, ROPE_IDLE, ROPE_TAUT, SMOKE
from retrospeedlab.games.cinderhook.effects import signal, spray
from retrospeedlab.games.cinderhook.hazards import vent_lift
from retrospeedlab.games.cinderhook.layout import (
    AIRTIME,
    CHAIN,
    COYOTE,
    FACING,
    GROUNDED,
    JUMP_BUFFER,
    JUMPING,
    ROPE,
    STRIDE,
    TRAIL,
    TRAIL_LIFE,
    TRAIL_NEXT,
    TRAIL_POINTS,
    TRAIL_SIZE,
    TRAIL_X,
    TRAIL_Y,
    WICK,
)
from retrospeedlab.games.cinderhook.motion import hero_pixel, set_velocity, slide, velocity
from retrospeedlab.games.cinderhook.rope import constrain
from retrospeedlab.games.cinderhook.solids import blocked
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.tuning import (
    AIR_ACCEL,
    COYOTE_FRAMES,
    GRAVITY,
    GROUND_ACCEL,
    GROUND_DRAG,
    GROUND_REFILL,
    HERO_HALF_HEIGHT,
    JUMP_BUFFER_FRAMES,
    JUMP_CUT,
    JUMP_SPEED,
    LANDING_SPEED,
    PUMP,
    RUN_SPEED,
    TERMINAL,
    TRAIL_EVERY,
    TRAIL_FRAMES,
    VENT_RISE_LIMIT,
    WICK_MAX,
)
from retrospeedlab.games.shared.pad import LEFT, RIGHT, B
from retrospeedlab.games.shared.ram import set_word, word

TRAIL_SPEED = 64
BYTE_LIMIT = 0xFF


def approach(value: int, target: int, rate: int) -> int:
    return min(target, value + rate) if value < target else max(target, value - rate)


def steer(ram: bytearray, held: int) -> None:
    direction = bool(held & RIGHT) - bool(held & LEFT)
    if direction:
        ram[FACING] = int(direction < 0)
    vx, vy = velocity(ram)
    if ram[ROPE] == ROPE_TAUT:
        vx += direction * PUMP
    elif ram[GROUNDED]:
        fast = direction and vx * direction > RUN_SPEED
        vx = approach(vx, direction * RUN_SPEED, GROUND_DRAG if fast else GROUND_ACCEL)
    elif direction and vx * direction < RUN_SPEED:
        vx = approach(vx, direction * RUN_SPEED, AIR_ACCEL)
    set_velocity(ram, vx, vy)


def jump(ram: bytearray, held: int, pressed: int) -> None:
    ram[JUMP_BUFFER] = JUMP_BUFFER_FRAMES if pressed & B else max(0, ram[JUMP_BUFFER] - 1)
    vx, vy = velocity(ram)
    if ram[JUMPING] and not held & B and vy < -JUMP_CUT:
        set_velocity(ram, vx, -JUMP_CUT)
    if vy >= 0:
        ram[JUMPING] = 0
    if not ram[JUMP_BUFFER] or not (ram[GROUNDED] or ram[COYOTE]):
        return
    set_velocity(ram, vx, -JUMP_SPEED)
    ram[JUMP_BUFFER], ram[GROUNDED], ram[COYOTE], ram[JUMPING] = 0, 0, 0, 1
    signal(ram, JUMP)
    x, y = hero_pixel(ram)
    spray(ram, (x, y + HERO_HALF_HEIGHT), SMOKE, 3, (0, -1))


def move(ram: bytearray, course: Course) -> None:
    vx, vy = velocity(ram)
    vy = vy + GRAVITY if ram[ROPE] == ROPE_TAUT else min(TERMINAL, vy + GRAVITY)
    lift = vent_lift(ram, course)
    if lift and vy > VENT_RISE_LIMIT:
        vy = max(VENT_RISE_LIMIT, vy - lift)
    set_velocity(ram, vx, vy)
    if slide(ram, course, 0, vx):
        set_velocity(ram, 0, vy)
    if slide(ram, course, 1, vy):
        set_velocity(ram, velocity(ram)[0], 0)
    constrain(ram, course)


def settle(ram: bytearray, course: Course) -> None:
    x, y = hero_pixel(ram)
    grounded = blocked(course, x, y + 1) and velocity(ram)[1] >= 0
    if grounded and not ram[GROUNDED] and (ram[AIRTIME] > 8 or velocity(ram)[1] > LANDING_SPEED):
        signal(ram, LAND)
        spray(ram, (x, y + HERO_HALF_HEIGHT), SMOKE, 4, (0, -1))
    ram[GROUNDED] = int(grounded)
    ram[COYOTE] = COYOTE_FRAMES if grounded else max(0, ram[COYOTE] - 1)
    ram[AIRTIME] = 0 if grounded else min(BYTE_LIMIT, ram[AIRTIME] + 1)
    moving = grounded and velocity(ram)[0] != 0
    ram[STRIDE] = (ram[STRIDE] + 1) % (BYTE_LIMIT + 1) if moving else 0
    if grounded:
        ram[CHAIN] = 0
        if ram[ROPE] == ROPE_IDLE:
            set_word(ram, WICK, min(WICK_MAX, word(ram, WICK) + GROUND_REFILL))


def leave_trail(ram: bytearray) -> None:
    vx, vy = velocity(ram)
    if ram[GROUNDED] or ram[AIRTIME] % TRAIL_EVERY or vx * vx + vy * vy < TRAIL_SPEED * TRAIL_SPEED:
        return
    slot = ram[TRAIL_NEXT]
    ram[TRAIL_NEXT] = (slot + 1) % TRAIL_POINTS
    base = TRAIL + slot * TRAIL_SIZE
    x, y = hero_pixel(ram)
    ram[base + TRAIL_LIFE] = TRAIL_FRAMES
    set_word(ram, base + TRAIL_X, max(0, x))
    ram[base + TRAIL_Y] = max(0, min(BYTE_LIMIT, y))


def update_hero(ram: bytearray, course: Course, held: int, pressed: int) -> None:
    steer(ram, held)
    jump(ram, held, pressed)
    move(ram, course)
    settle(ram, course)
    leave_trail(ram)
