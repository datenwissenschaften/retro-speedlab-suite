from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.body import place, set_velocity, spot, velocity, wrapped
from retrospeedlab.games.goose_joust.codes import (
    CLANG,
    CYGNET,
    ENTER,
    GLIDE,
    HURT,
    POINTS,
    QUEEN_HIT,
    RECOIL,
    SWOOP,
    WINDUP,
)
from retrospeedlab.games.goose_joust.effects import feathers, popup, shake
from retrospeedlab.games.goose_joust.layout import (
    BODY_X,
    BODY_Y,
    BOSS,
    BOSS_AIM_X,
    BOSS_AIM_Y,
    BOSS_FLASH,
    BOSS_HP,
    BOSS_STATE,
    BOSS_TIMER,
    CLOCK,
    HERO,
    INVULNERABLE,
)
from retrospeedlab.games.goose_joust.palette import WHITE
from retrospeedlab.games.goose_joust.riders import riding
from retrospeedlab.games.goose_joust.rivals import free_slot, hatch_rival
from retrospeedlab.games.goose_joust.score import add_score
from retrospeedlab.games.goose_joust.trig import swing
from retrospeedlab.games.goose_joust.tuning import BOUNCE, QUEEN_POINTS, SUB, WIDE
from retrospeedlab.games.shared.ram import Memory, set_word, word

QUEEN_HP = 8
ENTER_TO = (128, 70)
ENTER_FRAMES, WINDUP_FRAMES, SWOOP_FRAMES, RECOIL_FRAMES = 110, 40, 64, 70
GLIDE_FRAMES, GLIDE_HURRY = 170, 14
FIGURE_PERIOD, FIGURE_WIDE, FIGURE_TALL, FIGURE_TOP = 640, 92, 22, 66
GLIDE_SPEED, SWOOP_SPEED, RECOIL_SPEED, ACCEL = 20, 38, 28, 2
RECOIL_HEIGHT = 40
LOWEST = 186
HALF, TALL, BACK = 15, 26, 12
SIDE_SLACK, BELOW_SLACK = 5, 6
SEEK_GAIN = 4
HIT_BOUNCE, BOUNCE_LIFT = 30, 12
HIT_SHAKE = 12
POINT_STEP = 5


def queen_alive(ram: Memory) -> bool:
    return ram[BOSS_HP] > 0


def queen_spot(ram: Memory) -> tuple[int, int]:
    return spot(ram, BOSS)


def call_queen(ram: bytearray) -> None:
    place(ram, BOSS, ENTER_TO[0], 0)
    ram[BOSS_HP], ram[BOSS_STATE], ram[BOSS_TIMER], ram[BOSS_FLASH] = QUEEN_HP, ENTER, ENTER_FRAMES, 0


def approach(value: int, target: int, step: int) -> int:
    return min(target, value + step) if value < target else max(target, value - step)


def seek(ram: bytearray, target: tuple[int, int], speed: int) -> None:
    x, y = spot(ram, BOSS)
    vx, vy = velocity(ram, BOSS)
    want_x = max(-speed, min(speed, wrapped(target[0] - x) * SEEK_GAIN))
    want_y = max(-speed, min(speed, (target[1] - y) * SEEK_GAIN))
    vx, vy = approach(vx, want_x, ACCEL), approach(vy, want_y, ACCEL)
    set_velocity(ram, BOSS, vx, vy)
    set_word(ram, BOSS + BODY_X, (word(ram, BOSS + BODY_X) + vx) % WIDE)
    set_word(ram, BOSS + BODY_Y, max(0, min(LOWEST * SUB, word(ram, BOSS + BODY_Y) + vy)))


def figure(time: int) -> tuple[int, int]:
    return ENTER_TO[0] + swing(time, FIGURE_PERIOD, FIGURE_WIDE), FIGURE_TOP + swing(
        time * 2, FIGURE_PERIOD, FIGURE_TALL
    )


def shift(ram: bytearray, state: int, frames: int) -> None:
    ram[BOSS_STATE], ram[BOSS_TIMER] = state, frames


def next_state(ram: bytearray) -> None:
    state = ram[BOSS_STATE]
    if state == GLIDE:
        shift(ram, WINDUP, WINDUP_FRAMES)
    elif state == WINDUP:
        hx, hy = spot(ram, HERO)
        ram[BOSS_AIM_X], ram[BOSS_AIM_Y] = hx, min(LOWEST, hy)
        shift(ram, SWOOP, SWOOP_FRAMES)
    else:
        shift(ram, GLIDE, GLIDE_FRAMES - (QUEEN_HP - ram[BOSS_HP]) * GLIDE_HURRY)


def target(ram: bytearray, time: int) -> tuple[tuple[int, int], int]:
    state = ram[BOSS_STATE]
    if state == ENTER:
        return ENTER_TO, GLIDE_SPEED
    if state == WINDUP:
        return queen_spot(ram), GLIDE_SPEED
    if state == SWOOP:
        return (ram[BOSS_AIM_X], ram[BOSS_AIM_Y]), SWOOP_SPEED
    if state == RECOIL:
        return (queen_spot(ram)[0], RECOIL_HEIGHT), RECOIL_SPEED
    return figure(time), GLIDE_SPEED


def update_queen(ram: bytearray) -> None:
    ram[BOSS_FLASH] = max(0, ram[BOSS_FLASH] - 1)
    ram[BOSS_TIMER] = max(0, ram[BOSS_TIMER] - 1)
    if not ram[BOSS_TIMER]:
        next_state(ram)
    seek(ram, *target(ram, word(ram, CLOCK)))


def summon(ram: bytearray, arena: Arena) -> None:
    slot = free_slot(ram)
    if slot is not None and len(riding(ram)) < arena.crowd:
        hatch_rival(ram, slot, CYGNET, *queen_spot(ram))


def strike(ram: bytearray, arena: Arena, x: int, y: int) -> int:
    ram[BOSS_HP] -= 1
    ram[BOSS_FLASH] = RECOIL_FRAMES
    shift(ram, RECOIL, RECOIL_FRAMES)
    set_velocity(ram, HERO, velocity(ram, HERO)[0], -HIT_BOUNCE)
    add_score(ram, QUEEN_POINTS)
    popup(ram, x, y - TALL, POINTS, QUEEN_POINTS // POINT_STEP)
    feathers(ram, x, y - BACK, WHITE)
    shake(ram, HIT_SHAKE)
    if ram[BOSS_HP]:
        summon(ram, arena)
    return QUEEN_HIT


def queen_joust(ram: bytearray, arena: Arena) -> int:
    if not queen_alive(ram) or ram[BOSS_STATE] == ENTER:
        return 0
    hx, hy = spot(ram, HERO)
    x, y = queen_spot(ram)
    dx = wrapped(hx - x)
    if abs(dx) >= HALF + SIDE_SLACK or not y - TALL < hy < y + BELOW_SLACK:
        return 0
    if hy < y - BACK and not ram[BOSS_FLASH]:
        return strike(ram, arena, x, y)
    if ram[BOSS_FLASH] or ram[INVULNERABLE] or hy < y - BACK:
        set_velocity(ram, HERO, (1 if dx >= 0 else -1) * BOUNCE, -BOUNCE_LIFT)
        return CLANG
    return HURT
