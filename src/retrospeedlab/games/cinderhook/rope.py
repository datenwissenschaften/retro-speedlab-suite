from math import sqrt

from retrospeedlab.games.cinderhook.aim import aim_vector, pick_target
from retrospeedlab.games.cinderhook.anchors import broken, point_of, strain_anchor
from retrospeedlab.games.cinderhook.codes import (
    ASH,
    EMBER,
    FIRE,
    LATCH,
    NO_ANCHOR,
    POP_CHAIN,
    POP_SNAP,
    RELEASE,
    ROPE_FLYING,
    ROPE_IDLE,
    ROPE_TAUT,
    ROPE_WHIFF,
    SNAP,
    SPARK,
    WHIFF,
)
from retrospeedlab.games.cinderhook.effects import burst, popup, signal, spray
from retrospeedlab.games.cinderhook.layout import (
    AIM_X,
    AIM_Y,
    ANCHOR,
    BEST_CHAIN,
    CHAIN,
    FACING,
    GROUNDED,
    HANG,
    HEAD_X,
    HEAD_Y,
    HOOK_BUFFER,
    HOOKS,
    ROPE,
    ROPE_LENGTH,
    TARGET,
    WICK,
)
from retrospeedlab.games.cinderhook.motion import hero_pixel, hero_position, set_velocity, slide, velocity
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.tuning import BURN, COUNT_LIMIT, HOOK_BUFFER_FRAMES, HOOK_SPEED, MIN_ROPE, SUBPIXELS
from retrospeedlab.games.shared.pad import A
from retrospeedlab.games.shared.ram import Memory, set_byte, set_triple, set_word, signed_word, triple, word

WHIFF_FRAMES = 12
AIM_SCALE = 100
ASH_EVERY = 3
CHAIN_POPUP = 2
CHAIN_LIMIT = 99
CENTER = SUBPIXELS // 2


def anchor_sub(ram: Memory, course: Course) -> tuple[int, int]:
    x, y = point_of(ram, course, ram[ANCHOR])
    return x * SUBPIXELS + CENTER, y * SUBPIXELS + CENTER


def offset(ram: Memory, course: Course) -> tuple[int, int, float]:
    anchor = anchor_sub(ram, course)
    x, y = hero_position(ram)
    dx, dy = x - anchor[0], y - anchor[1]
    return dx, dy, sqrt(dx * dx + dy * dy)


def fire(ram: bytearray, target: int) -> None:
    x, y = hero_position(ram)
    ram[ROPE], ram[ANCHOR], ram[HOOK_BUFFER] = ROPE_FLYING, target, 0
    set_triple(ram, HEAD_X, x)
    set_word(ram, HEAD_Y, y)
    set_word(ram, HOOKS, min(COUNT_LIMIT, word(ram, HOOKS) + 1))
    signal(ram, FIRE)


def latch(ram: bytearray, course: Course) -> None:
    distance = offset(ram, course)[2]
    ram[ROPE], ram[HANG] = ROPE_TAUT, 0
    set_word(ram, ROPE_LENGTH, max(MIN_ROPE + BURN, min(int(distance), word(ram, WICK))))
    anchor = point_of(ram, course, ram[ANCHOR])
    if not ram[GROUNDED]:
        ram[CHAIN] = min(CHAIN_LIMIT, ram[CHAIN] + 1)
        ram[BEST_CHAIN] = max(ram[BEST_CHAIN], ram[CHAIN])
        if ram[CHAIN] >= CHAIN_POPUP:
            popup(ram, POP_CHAIN, ram[CHAIN], (anchor[0], anchor[1] - 10))
    signal(ram, LATCH)
    burst(ram, anchor, SPARK, 5, 10)


def fly(ram: bytearray, course: Course) -> None:
    if broken(ram, course, ram[ANCHOR]):
        ram[ROPE] = ROPE_IDLE
        return
    target = anchor_sub(ram, course)
    head = triple(ram, HEAD_X), signed_word(ram, HEAD_Y)
    dx, dy = target[0] - head[0], target[1] - head[1]
    distance = sqrt(dx * dx + dy * dy)
    if distance <= HOOK_SPEED:
        set_triple(ram, HEAD_X, target[0])
        set_word(ram, HEAD_Y, target[1])
        latch(ram, course)
        return
    set_triple(ram, HEAD_X, head[0] + round(dx * HOOK_SPEED / distance))
    set_word(ram, HEAD_Y, head[1] + round(dy * HOOK_SPEED / distance))


def snap(ram: bytearray, course: Course) -> None:
    anchor = point_of(ram, course, ram[ANCHOR])
    ram[ROPE] = ROPE_IDLE
    signal(ram, SNAP)
    popup(ram, POP_SNAP, 0, (anchor[0], anchor[1] - 10))
    burst(ram, anchor, EMBER, 8, 12)


def keep_spin(ram: bytearray, course: Course, old: int, new: int) -> None:
    dx, dy, distance = offset(ram, course)
    if not distance or distance < old - SUBPIXELS:
        return
    vx, vy = velocity(ram)
    rx, ry = dx / distance, dy / distance
    radial = vx * rx + vy * ry
    gain = old / new
    set_velocity(ram, round(radial * rx + (vx - radial * rx) * gain), round(radial * ry + (vy - radial * ry) * gain))


def burn(ram: bytearray, course: Course) -> None:
    old = word(ram, ROPE_LENGTH)
    new = old - BURN
    set_word(ram, WICK, max(0, word(ram, WICK) - BURN))
    ram[HANG] = min(0xFF, ram[HANG] + 1)
    if strain_anchor(ram, course, ram[ANCHOR]) or new < MIN_ROPE or not word(ram, WICK):
        snap(ram, course)
        return
    set_word(ram, ROPE_LENGTH, new)
    keep_spin(ram, course, old, new)
    if ram[HANG] % ASH_EVERY == 0:
        spray(ram, hero_pixel(ram), ASH, 1, (0, 1))


def constrain(ram: bytearray, course: Course) -> None:
    if ram[ROPE] != ROPE_TAUT:
        return
    dx, dy, distance = offset(ram, course)
    length = word(ram, ROPE_LENGTH)
    if distance <= length:
        return
    slide(ram, course, 0, round(dx * length / distance) - dx)
    slide(ram, course, 1, round(dy * length / distance) - dy)
    vx, vy = velocity(ram)
    rx, ry = dx / distance, dy / distance
    radial = vx * rx + vy * ry
    if radial > 0:
        set_velocity(ram, round(vx - radial * rx), round(vy - radial * ry))


def whiff(ram: bytearray) -> None:
    ram[ROPE], ram[HANG] = ROPE_WHIFF, WHIFF_FRAMES
    signal(ram, WHIFF)


def let_go(ram: bytearray) -> None:
    if ram[ROPE] == ROPE_TAUT:
        signal(ram, RELEASE)
    ram[ROPE] = ROPE_IDLE


def buffer_hook(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & A:
        ram[HOOK_BUFFER] = HOOK_BUFFER_FRAMES
    elif held & A:
        ram[HOOK_BUFFER] = max(0, ram[HOOK_BUFFER] - 1)
    else:
        ram[HOOK_BUFFER] = 0


def idle_rope(ram: bytearray, course: Course, pressed: int) -> None:
    if ram[HOOK_BUFFER] and ram[TARGET] != NO_ANCHOR:
        fire(ram, ram[TARGET])
        fly(ram, course)
    elif pressed & A:
        whiff(ram)
    elif ram[ROPE] == ROPE_WHIFF:
        ram[HANG] = max(0, ram[HANG] - 1)
        if not ram[HANG]:
            ram[ROPE] = ROPE_IDLE


def update_rope(ram: bytearray, course: Course, held: int, pressed: int) -> None:
    aim = aim_vector(held, bool(ram[FACING]))
    set_byte(ram, AIM_X, round(aim[0] * AIM_SCALE))
    set_byte(ram, AIM_Y, round(aim[1] * AIM_SCALE))
    if ram[ROPE] in (ROPE_FLYING, ROPE_TAUT) and not held & A:
        let_go(ram)
    buffer_hook(ram, held, pressed)
    if ram[ROPE] != ROPE_FLYING:
        ram[TARGET] = pick_target(ram, course, held)
    if ram[ROPE] in (ROPE_IDLE, ROPE_WHIFF):
        idle_rope(ram, course, pressed)
    elif ram[ROPE] == ROPE_FLYING:
        fly(ram, course)
    else:
        burn(ram, course)
