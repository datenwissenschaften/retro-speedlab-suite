from retrospeedlab.games.comet_courier.codes import BOSS_HIT, DEFEATED, MUSIC, SHOOT, SMASH, STOMP
from retrospeedlab.games.comet_courier.effects import add_score, shake, signal
from retrospeedlab.games.comet_courier.harm import hurt
from retrospeedlab.games.comet_courier.layout import (
    BOSS_HP,
    BOSS_INVULNERABLE,
    BOSS_PHASE,
    BOSS_TIMER,
    BOSS_VX,
    BOSS_VY,
    BOSS_X,
    BOSS_Y,
    MODE,
    MODE_TIMER,
    RNG,
)
from retrospeedlab.games.comet_courier.pip import Pip
from retrospeedlab.games.comet_courier.shots import fire
from retrospeedlab.games.comet_courier.stages import Stage
from retrospeedlab.games.comet_courier.tuning import DEFEATED_FRAMES, STOMP_RISE, TILE
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

WALK, WINDUP, CHARGE, STUNNED, VOLLEY, HOP = range(6)
BOSS_SIZE = 32
MAX_HP = 16
RAGE_HP = 8
BOX = (3, 6, 26, 26)
STOMP_REACH = 10
WALK_FRAMES, RAGE_WALK_FRAMES = 90, 60
WINDUP_FRAMES, RAGE_WINDUP_FRAMES = 32, 20
STUN_FRAMES = 90
VOLLEY_FRAMES = 48
VOLLEY_EVERY = 12
CHARGE_SPEED = 4
HOP_RISE = -7
HOP_SPEED = 2
HOP_GRAVITY_EVERY = 2
WAVE_SPEED = 3
BOLT_SPEED = 2
HIT_INVULNERABLE = 50
PUSH_SPEED = 0x300
HIT_SHAKE = 10
DEFEAT_SHAKE = 40
BOSS_SCORE = 500
DEFEAT_SCORE = 10000
WALL_SHAKE = 12


def spawn_boss(ram: bytearray, stage: Stage) -> None:
    if stage.boss is None:
        return
    column, row = stage.boss
    set_word(ram, BOSS_X, column * TILE)
    ram[BOSS_Y] = floor_y(row)
    ram[BOSS_HP], ram[BOSS_PHASE], ram[BOSS_TIMER] = MAX_HP, WALK, WALK_FRAMES
    ram[BOSS_VX] = ram[BOSS_VY] = ram[BOSS_INVULNERABLE] = 0


def floor_y(row: int) -> int:
    return (row + 1) * TILE - BOSS_SIZE


def raging(ram: bytes | bytearray) -> bool:
    return ram[BOSS_HP] <= RAGE_HP


def bounds(stage: Stage) -> tuple[int, int]:
    return TILE, (stage.width - 1) * TILE - BOSS_SIZE


def toward_player(ram: bytearray, pip: Pip) -> int:
    return 1 if pip.left + 5 > word(ram, BOSS_X) + BOSS_SIZE // 2 else -1


def enter(ram: bytearray, phase: int, frames: int) -> None:
    ram[BOSS_PHASE], ram[BOSS_TIMER] = phase, frames


def walk(ram: bytearray, stage: Stage, pip: Pip) -> None:
    speed = 2 if raging(ram) else 1
    left, right = bounds(stage)
    set_word(ram, BOSS_X, max(left, min(right, word(ram, BOSS_X) + toward_player(ram, pip) * speed)))
    if not ram[BOSS_TIMER]:
        enter(ram, WINDUP, RAGE_WINDUP_FRAMES if raging(ram) else WINDUP_FRAMES)


def wind_up(ram: bytearray, pip: Pip) -> None:
    if ram[BOSS_TIMER]:
        return
    set_byte(ram, BOSS_VX, toward_player(ram, pip) * CHARGE_SPEED)
    enter(ram, CHARGE, 0)


def charge(ram: bytearray, stage: Stage) -> None:
    left, right = bounds(stage)
    x = word(ram, BOSS_X) + signed_byte(ram, BOSS_VX)
    set_word(ram, BOSS_X, max(left, min(right, x)))
    if left < x < right:
        return
    enter(ram, STUNNED, STUN_FRAMES)
    shake(ram, WALL_SHAKE)
    signal(ram, SMASH)


def recover(ram: bytearray) -> None:
    if ram[BOSS_TIMER]:
        return
    if next_random(ram, RNG) & 1:
        enter(ram, VOLLEY, VOLLEY_FRAMES)
        return
    set_byte(ram, BOSS_VY, HOP_RISE)
    enter(ram, HOP, 0)


def volley(ram: bytearray, pip: Pip) -> None:
    if ram[BOSS_TIMER] % VOLLEY_EVERY == 0 and ram[BOSS_TIMER]:
        direction = toward_player(ram, pip)
        rise = (next_random(ram, RNG) % 3) - 2
        fire(ram, word(ram, BOSS_X) + 12, ram[BOSS_Y] + 8, direction * BOLT_SPEED, rise if raging(ram) else 0)
        signal(ram, SHOOT)
    if not ram[BOSS_TIMER]:
        enter(ram, WALK, RAGE_WALK_FRAMES if raging(ram) else WALK_FRAMES)


def hop(ram: bytearray, stage: Stage, pip: Pip) -> None:
    left, right = bounds(stage)
    set_word(ram, BOSS_X, max(left, min(right, word(ram, BOSS_X) + toward_player(ram, pip) * HOP_SPEED)))
    rise = signed_byte(ram, BOSS_VY) + (ram[BOSS_TIMER] % HOP_GRAVITY_EVERY == 0)
    ground = floor_y(stage.boss[1] if stage.boss is not None else 0)
    ram[BOSS_TIMER] = (ram[BOSS_TIMER] + 1) & 0xFF
    set_byte(ram, BOSS_VY, rise)
    ram[BOSS_Y] = min(ground, ram[BOSS_Y] + rise)
    if ram[BOSS_Y] < ground or rise < 0:
        return
    for direction in (-1, 1):
        fire(ram, word(ram, BOSS_X) + 12, ground + BOSS_SIZE - 8, direction * WAVE_SPEED, 0)
    shake(ram, WALL_SHAKE)
    signal(ram, SMASH)
    enter(ram, WALK, RAGE_WALK_FRAMES if raging(ram) else WALK_FRAMES)


def damage(ram: bytearray, amount: int) -> None:
    ram[BOSS_HP] = max(0, ram[BOSS_HP] - amount)
    ram[BOSS_INVULNERABLE] = HIT_INVULNERABLE
    add_score(ram, BOSS_SCORE * amount)
    shake(ram, HIT_SHAKE)
    signal(ram, BOSS_HIT)
    if ram[BOSS_HP]:
        return
    ram[MODE], ram[MODE_TIMER] = DEFEATED, DEFEATED_FRAMES
    add_score(ram, DEFEAT_SCORE)
    shake(ram, DEFEAT_SHAKE)
    signal(ram, MUSIC)


def clash(ram: bytearray, pip: Pip) -> None:
    stunned = ram[BOSS_PHASE] == STUNNED
    from_above = pip.vy > 0 and pip.bottom <= ram[BOSS_Y] + BOX[1] + STOMP_REACH
    if from_above:
        pip.vy, pip.dash_ready = STOMP_RISE, 1
        signal(ram, STOMP)
        if not ram[BOSS_INVULNERABLE]:
            damage(ram, 2 if stunned else 1)
        return
    away = -toward_player(ram, pip)
    if pip.blazing or (pip.dash_timer and stunned):
        if not ram[BOSS_INVULNERABLE]:
            damage(ram, (3 if stunned else 2) if pip.blazing else 2)
        pip.vx, pip.vy, pip.heat, pip.dash_timer, pip.dash_ready = away * PUSH_SPEED, STOMP_RISE, 0, 0, 1
        return
    if ram[BOSS_INVULNERABLE]:
        pip.vx = away * PUSH_SPEED
        return
    hurt(ram, pip)


def update_boss(ram: bytearray, stage: Stage, pip: Pip) -> None:
    if stage.boss is None or not ram[BOSS_HP]:
        return
    ram[BOSS_INVULNERABLE] = max(0, ram[BOSS_INVULNERABLE] - 1)
    phase = ram[BOSS_PHASE]
    if phase != HOP:
        ram[BOSS_TIMER] = max(0, ram[BOSS_TIMER] - 1)
    if phase == WALK:
        walk(ram, stage, pip)
    elif phase == WINDUP:
        wind_up(ram, pip)
    elif phase == CHARGE:
        charge(ram, stage)
    elif phase == STUNNED:
        recover(ram)
    elif phase == VOLLEY:
        volley(ram, pip)
    else:
        hop(ram, stage, pip)
    left, top, width, height = BOX
    if pip.overlaps(word(ram, BOSS_X) + left, ram[BOSS_Y] + top, width, height):
        clash(ram, pip)
