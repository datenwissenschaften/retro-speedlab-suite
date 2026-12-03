from retrospeedlab.games.caromfist.body import arena, hero_spot
from retrospeedlab.games.caromfist.cargo import pushed_out
from retrospeedlab.games.caromfist.codes import AIR, JUMP, KICK, STAGGER, STAND
from retrospeedlab.games.caromfist.effects import signal
from retrospeedlab.games.caromfist.fists import press_attack, update_fists
from retrospeedlab.games.caromfist.layout import (
    FACING,
    HERO_STATE,
    HERO_TIMER,
    HERO_VZ,
    HERO_X,
    HERO_Y,
    HERO_Z,
    INVULNERABLE,
    KICKED,
    KNOCK,
    STRIDE,
)
from retrospeedlab.games.caromfist.tuning import (
    BELT_BOTTOM,
    BELT_TOP,
    FALL_LIMIT,
    GRAVITY_EVERY,
    HERO_SPEED,
    JUMP_SPEED,
)
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, A, B
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte

STRIDE_LIMIT = 0xFF


def axis(held: int, low: int, high: int) -> int:
    return (held & high > 0) - (held & low > 0)


def move_to(ram: bytearray, x: int, y: int) -> None:
    left, right = arena(ram)
    y = max(BELT_TOP, min(BELT_BOTTOM, y))
    set_word(ram, HERO_X, max(left, min(right, pushed_out(ram, (x, y)))))
    ram[HERO_Y] = y


def walk(ram: bytearray, held: int) -> None:
    dx, dy = axis(held, LEFT, RIGHT), axis(held, UP, DOWN)
    if dx:
        ram[FACING] = int(dx < 0)
    ram[STRIDE] = (ram[STRIDE] + 1) % STRIDE_LIMIT if dx or dy else 0
    x, y = hero_spot(ram)
    move_to(ram, x + dx * HERO_SPEED, y + dy)


def soar(ram: bytearray, held: int) -> None:
    x, y = hero_spot(ram)
    move_to(ram, x + axis(held, LEFT, RIGHT) * HERO_SPEED, y)
    ram[HERO_TIMER] = (ram[HERO_TIMER] + 1) % STRIDE_LIMIT
    vz = signed_byte(ram, HERO_VZ)
    z = ram[HERO_Z] + vz
    if ram[HERO_TIMER] % GRAVITY_EVERY == 0:
        set_byte(ram, HERO_VZ, max(FALL_LIMIT, vz - 1))
    if z <= 0 and vz < 0:
        ram[HERO_Z], ram[HERO_STATE], ram[KICKED] = 0, STAND, 0
        set_byte(ram, HERO_VZ, 0)
        return
    ram[HERO_Z] = max(0, z)


def stagger(ram: bytearray) -> None:
    x, y = hero_spot(ram)
    move_to(ram, x + signed_byte(ram, KNOCK), y)
    ram[HERO_TIMER] = max(0, ram[HERO_TIMER] - 1)
    if not ram[HERO_TIMER]:
        ram[HERO_STATE] = STAND


def jump(ram: bytearray) -> None:
    ram[HERO_STATE], ram[HERO_TIMER], ram[KICKED] = AIR, 0, 0
    set_byte(ram, HERO_VZ, JUMP_SPEED)
    signal(ram, JUMP)


def update_hero(ram: bytearray, held: int, pressed: int) -> None:
    ram[INVULNERABLE] = max(0, ram[INVULNERABLE] - 1)
    state = ram[HERO_STATE]
    if state == STAGGER:
        stagger(ram)
    elif state in (AIR, KICK):
        soar(ram, held)
    elif state == STAND:
        if pressed & B:
            jump(ram)
        else:
            walk(ram, held)
    if pressed & A:
        press_attack(ram, held)
    update_fists(ram, held)
