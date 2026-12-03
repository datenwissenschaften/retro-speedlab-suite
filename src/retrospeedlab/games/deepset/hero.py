from retrospeedlab.games.deepset.body import block_under, blocked_below, hero_center, hero_pixel, solid_box
from retrospeedlab.games.deepset.codes import CHIP, DUST, GONE, JUMP, LAND, POP_SMASH, SMASH
from retrospeedlab.games.deepset.combo import end_combo
from retrospeedlab.games.deepset.effects import popup, shake, signal, spray
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.layout import (
    AIRTIME,
    AMMO,
    COYOTE,
    DIVING,
    FACING,
    FIRE_ARMED,
    FIRE_COOLDOWN,
    FOE_SIZE,
    FOE_STATE,
    FOES,
    GROUNDED,
    HERO_VX,
    HERO_VY,
    HERO_X,
    HERO_Y,
    IFRAMES,
    JUMP_BUFFER,
    JUMP_HELD,
    MUZZLE,
    STRIDE,
    TRAIL,
    TRAIL_LIFE,
    TRAIL_NEXT,
    TRAIL_POINTS,
    TRAIL_SIZE,
    TRAIL_X,
    TRAIL_Y,
)
from retrospeedlab.games.deepset.mortar import fire
from retrospeedlab.games.deepset.terrain import cell_span, crumble
from retrospeedlab.games.deepset.tuning import (
    AIR_ACCEL,
    COYOTE_FRAMES,
    DIVE_GRAVITY,
    DIVE_TERMINAL,
    GRAVITY,
    GROUND_ACCEL,
    HERO_HEIGHT,
    HERO_WIDTH,
    JUMP_BUFFER_FRAMES,
    JUMP_CUT,
    JUMP_SPEED,
    LANDING_SPEED,
    MAX_AMMO,
    RUN_SPEED,
    SMASH_REACH,
    SUBPIXELS,
    TERMINAL,
    TILE,
    TRAIL_EVERY,
    TRAIL_FRAMES,
)
from retrospeedlab.games.shared.pad import LEFT, RIGHT, A, B
from retrospeedlab.games.shared.ram import set_triple, set_word, signed_word, triple

BYTE_LIMIT = 0xFF
SMASH_SHAKE = 3


def run(ram: bytearray, held: int) -> None:
    direction = bool(held & RIGHT) - bool(held & LEFT)
    speed = signed_word(ram, HERO_VX)
    accel = GROUND_ACCEL if ram[GROUNDED] else AIR_ACCEL
    target = direction * RUN_SPEED
    speed = min(target, speed + accel) if speed < target else max(target, speed - accel)
    set_word(ram, HERO_VX, speed)
    if direction:
        ram[FACING] = int(direction < 0)


def jump(ram: bytearray) -> None:
    set_word(ram, HERO_VY, -JUMP_SPEED)
    ram[GROUNDED], ram[COYOTE], ram[JUMP_BUFFER], ram[FIRE_ARMED], ram[JUMP_HELD] = 0, 0, 0, 0, 1
    signal(ram, JUMP)
    x, y = hero_pixel(ram)
    spray(ram, (x + HERO_WIDTH // 2, y + HERO_HEIGHT), DUST, 3, (0, -2))


def release(ram: bytearray) -> None:
    ram[FIRE_ARMED] = 0
    if ram[JUMP_HELD] and signed_word(ram, HERO_VY) < -JUMP_CUT:
        set_word(ram, HERO_VY, -JUMP_CUT)
    ram[JUMP_HELD] = 0


def trigger(ram: bytearray, held: int, pressed: int) -> None:
    ram[JUMP_BUFFER] = JUMP_BUFFER_FRAMES if pressed & A else max(0, ram[JUMP_BUFFER] - 1)
    if ram[JUMP_BUFFER] and (ram[GROUNDED] or ram[COYOTE]):
        jump(ram)
        return
    if ram[GROUNDED]:
        return
    if not held & A:
        release(ram)
    elif pressed & A:
        ram[FIRE_ARMED] = 1
    if ram[FIRE_ARMED] and not ram[FIRE_COOLDOWN] and ram[AMMO]:
        fire(ram)


def slide(ram: bytearray, depth: Depth, amount: int) -> bool:
    x, y = hero_pixel(ram)
    target = signed_word(ram, HERO_X) + amount
    step = 1 if amount > 0 else -1
    while x != target // SUBPIXELS:
        if solid_box(ram, depth, x + step, y):
            set_word(ram, HERO_X, x * SUBPIXELS + (SUBPIXELS - 1 if step > 0 else 0))
            return True
        x += step
    set_word(ram, HERO_X, target)
    return False


def smash(ram: bytearray, depth: Depth, x: int, y: int) -> bool:
    foot = y + HERO_HEIGHT
    reach = cell_span(x - SMASH_REACH * TILE, HERO_WIDTH + 2 * SMASH_REACH * TILE)
    broken = any([crumble(ram, depth, column, foot // TILE) for column in reach])
    slot = block_under(ram, depth, x, foot)
    if slot is not None:
        ram[FOES + slot * FOE_SIZE + FOE_STATE] = GONE
    if not broken and slot is None:
        return False
    signal(ram, SMASH)
    shake(ram, SMASH_SHAKE)
    spray(ram, (x + HERO_WIDTH // 2, foot), CHIP, 8, (0, 2))
    popup(ram, (x + HERO_WIDTH // 2, foot - TILE), POP_SMASH, 0)
    return True


def descend(ram: bytearray, depth: Depth, x: int, y: int) -> bool:
    if not blocked_below(ram, depth, x, y):
        return True
    if not ram[DIVING] or not smash(ram, depth, x, y):
        return False
    return not blocked_below(ram, depth, x, y)


def drop(ram: bytearray, depth: Depth, amount: int) -> bool:
    x, y = hero_pixel(ram)
    target = triple(ram, HERO_Y) + amount
    step = 1 if amount > 0 else -1
    while y != target // SUBPIXELS:
        free = descend(ram, depth, x, y) if step > 0 else y > 0 and not solid_box(ram, depth, x, y - 1)
        if not free:
            set_triple(ram, HERO_Y, y * SUBPIXELS + (SUBPIXELS - 1 if step > 0 else 0))
            return True
        y += step
    set_triple(ram, HERO_Y, max(0, target))
    return False


def land(ram: bytearray, speed: int) -> None:
    ram[AMMO] = MAX_AMMO
    end_combo(ram, hero_center(ram))
    if speed < LANDING_SPEED:
        return
    signal(ram, LAND)
    x, y = hero_pixel(ram)
    spray(ram, (x + HERO_WIDTH // 2, y + HERO_HEIGHT), DUST, 4, (0, -2))


def fall(ram: bytearray, depth: Depth) -> None:
    diving = ram[DIVING]
    speed = min(
        DIVE_TERMINAL if diving else TERMINAL, signed_word(ram, HERO_VY) + (DIVE_GRAVITY if diving else GRAVITY)
    )
    if drop(ram, depth, speed) and speed < 0:
        speed = 0
    set_word(ram, HERO_VY, speed)
    grounded = blocked_below(ram, depth, *hero_pixel(ram))
    if grounded and not ram[GROUNDED]:
        land(ram, speed)
    ram[GROUNDED] = int(grounded)
    ram[COYOTE] = COYOTE_FRAMES if grounded else max(0, ram[COYOTE] - 1)
    ram[AIRTIME] = 0 if grounded else min(BYTE_LIMIT, ram[AIRTIME] + 1)
    if grounded:
        set_word(ram, HERO_VY, 0)
        ram[DIVING] = 0


def leave_trail(ram: bytearray) -> None:
    if not ram[DIVING] or ram[AIRTIME] % TRAIL_EVERY:
        return
    slot = ram[TRAIL_NEXT]
    ram[TRAIL_NEXT] = (slot + 1) % TRAIL_POINTS
    base = TRAIL + slot * TRAIL_SIZE
    x, y = hero_pixel(ram)
    ram[base + TRAIL_LIFE], ram[base + TRAIL_X] = TRAIL_FRAMES, max(0, min(BYTE_LIMIT, x))
    set_word(ram, base + TRAIL_Y, y)


def tick(ram: bytearray) -> None:
    for timer in (IFRAMES, MUZZLE, FIRE_COOLDOWN):
        ram[timer] = max(0, ram[timer] - 1)


def update_hero(ram: bytearray, depth: Depth, held: int, pressed: int) -> None:
    tick(ram)
    run(ram, held)
    trigger(ram, held, pressed)
    ram[DIVING] = int(bool(held & B) and not ram[GROUNDED])
    if slide(ram, depth, signed_word(ram, HERO_VX)):
        set_word(ram, HERO_VX, 0)
    fall(ram, depth)
    moving = ram[GROUNDED] and signed_word(ram, HERO_VX) != 0
    ram[STRIDE] = (ram[STRIDE] + 1) % (BYTE_LIMIT + 1) if moving else 0
    leave_trail(ram)
