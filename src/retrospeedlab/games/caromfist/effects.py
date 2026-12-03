from retrospeedlab.games.caromfist.codes import SPARK
from retrospeedlab.games.caromfist.layout import (
    BANNER,
    BANNER_TIMER,
    BANNER_VALUE,
    CAMERA,
    FX_RNG,
    GO_TIMER,
    PARTICLE_KIND,
    PARTICLE_LIFE,
    PARTICLE_NEXT,
    PARTICLE_SIZE,
    PARTICLE_SLOTS,
    PARTICLE_VX,
    PARTICLE_VY,
    PARTICLE_X,
    PARTICLE_Y,
    PARTICLES,
    POPUP_NEXT,
    POPUP_SIZE,
    POPUP_SLOTS,
    POPUP_TIMER,
    POPUP_VALUE,
    POPUP_X,
    POPUP_Y,
    POPUPS,
    SHAKE,
    SOUND_EVENTS,
)
from retrospeedlab.games.caromfist.tuning import BANNER_FRAMES, BYTE_LIMIT, POPUP_FRAMES, SCREEN_HEIGHT
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

PARTICLE_GRAVITY = 1
PARTICLE_TERMINAL = 3
PARTICLES_END = PARTICLES + PARTICLE_SLOTS * PARTICLE_SIZE
POPUPS_END = POPUPS + POPUP_SLOTS * POPUP_SIZE
SPREAD_RANGE = 256
FALL_EVERY = 3
BASE_LIFE = 14
LIFE_SPREAD = 5
POPUP_RISE_EVERY = 3
TIMERS = (SHAKE, BANNER_TIMER, GO_TIMER)


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def banner(ram: bytearray, kind: int, value: int) -> None:
    ram[BANNER], ram[BANNER_TIMER], ram[BANNER_VALUE] = kind, BANNER_FRAMES, min(BYTE_LIMIT, value)


def on_screen(ram: bytearray, spot: tuple[int, int]) -> tuple[int, int]:
    return max(0, min(BYTE_LIMIT, spot[0] - word(ram, CAMERA))), max(0, min(BYTE_LIMIT, spot[1]))


def spread(ram: bytearray, speed: int) -> int:
    return next_random(ram, FX_RNG) * (2 * speed + 1) // SPREAD_RANGE - speed


def emit(ram: bytearray, spot: tuple[int, int], velocity: tuple[int, int], kind: int, life: int) -> None:
    slot = ram[PARTICLE_NEXT] % PARTICLE_SLOTS
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    base = PARTICLES + slot * PARTICLE_SIZE
    ram[base + PARTICLE_LIFE], ram[base + PARTICLE_KIND] = max(1, min(BYTE_LIMIT, life)), kind
    ram[base + PARTICLE_X], ram[base + PARTICLE_Y] = on_screen(ram, spot)
    set_byte(ram, base + PARTICLE_VX, velocity[0])
    set_byte(ram, base + PARTICLE_VY, velocity[1])


def burst(ram: bytearray, spot: tuple[int, int], kind: int, count: int, speed: int) -> None:
    for _ in range(count):
        velocity = (spread(ram, speed), spread(ram, speed) - speed // 2)
        emit(ram, spot, velocity, kind, BASE_LIFE + spread(ram, LIFE_SPREAD))


def popup(ram: bytearray, spot: tuple[int, int], value: int) -> None:
    slot = ram[POPUP_NEXT] % POPUP_SLOTS
    ram[POPUP_NEXT] = (slot + 1) % POPUP_SLOTS
    base = POPUPS + slot * POPUP_SIZE
    ram[base + POPUP_X], ram[base + POPUP_Y] = on_screen(ram, spot)
    ram[base + POPUP_TIMER], ram[base + POPUP_VALUE] = POPUP_FRAMES, min(BYTE_LIMIT, value)


def move_particle(ram: bytearray, base: int) -> None:
    ram[base + PARTICLE_LIFE] -= 1
    vy = signed_byte(ram, base + PARTICLE_VY)
    if ram[base + PARTICLE_KIND] != SPARK and ram[base + PARTICLE_LIFE] % FALL_EVERY == 0:
        vy = min(PARTICLE_TERMINAL, vy + PARTICLE_GRAVITY)
        set_byte(ram, base + PARTICLE_VY, vy)
    x = ram[base + PARTICLE_X] + signed_byte(ram, base + PARTICLE_VX)
    y = ram[base + PARTICLE_Y] + vy
    if not 0 <= x <= BYTE_LIMIT or not 0 <= y < SCREEN_HEIGHT:
        ram[base + PARTICLE_LIFE] = 0
        return
    ram[base + PARTICLE_X], ram[base + PARTICLE_Y] = x, y


def tick_popups(ram: bytearray) -> None:
    if not any(ram[POPUPS + POPUP_TIMER : POPUPS_END : POPUP_SIZE]):
        return
    for base in range(POPUPS, POPUPS_END, POPUP_SIZE):
        if ram[base + POPUP_TIMER]:
            ram[base + POPUP_TIMER] -= 1
            if ram[base + POPUP_TIMER] % POPUP_RISE_EVERY == 0:
                ram[base + POPUP_Y] = max(0, ram[base + POPUP_Y] - 1)


def tick_effects(ram: bytearray) -> None:
    for address in TIMERS:
        ram[address] = max(0, ram[address] - 1)
    tick_popups(ram)
    lives = ram[PARTICLES + PARTICLE_LIFE : PARTICLES_END : PARTICLE_SIZE]
    if not any(lives):
        return
    for slot, life in enumerate(lives):
        if life:
            move_particle(ram, PARTICLES + slot * PARTICLE_SIZE)
