import math

from retrospeedlab.games.comet_courier.codes import (
    BOOM,
    DRONE,
    HOSTILE,
    ORB,
    ORB_FOE,
    SHOOT,
    SMASH,
    STAR,
    STOMP,
    TURRET,
    WALKER,
)
from retrospeedlab.games.comet_courier.effects import chain, shake, signal, spark
from retrospeedlab.games.comet_courier.harm import hurt
from retrospeedlab.games.comet_courier.layout import (
    ENEMIES,
    ENEMY_DIRECTION,
    ENEMY_HOME_Y,
    ENEMY_KIND,
    ENEMY_SIZE,
    ENEMY_SLOTS,
    ENEMY_TIMER,
    ENEMY_X,
    ENEMY_X_SUB,
    ENEMY_Y,
)
from retrospeedlab.games.comet_courier.motion import sign
from retrospeedlab.games.comet_courier.pip import Pip
from retrospeedlab.games.comet_courier.shots import fire
from retrospeedlab.games.comet_courier.stages import Stage
from retrospeedlab.games.comet_courier.terrain import blocks
from retrospeedlab.games.comet_courier.tuning import (
    HEAT_MAX,
    KILL_BOOST,
    ORB_HEAT,
    STOMP_HEAT,
    STOMP_RISE,
    TILE,
    TOP_SPEED,
)
from retrospeedlab.games.shared.ram import set_word, word

ACTIVE_RANGE = 200
SCREEN_CENTER = 128
WALKER_STEP = 0x80
WAVE_STEPS = 64
WAVE_HEIGHT = 12
WAVE = tuple(round(WAVE_HEIGHT * math.sin(math.tau * index / WAVE_STEPS)) for index in range(WAVE_STEPS))
ORB_RESPAWN = 120
TURRET_PERIOD = 100
TURRET_RANGE = 176
SHOT_SPEED = 2
STOMP_REACH = 8
DEFEAT_SHAKE = 4
BOXES = {WALKER: (1, 4, 14, 12), DRONE: (1, 2, 14, 12), ORB_FOE: (2, 2, 12, 12), TURRET: (1, 4, 14, 12)}


def spawn_foes(ram: bytearray, stage: Stage) -> None:
    for slot, (kind, x, y) in enumerate(stage.foes):
        base = ENEMIES + slot * ENEMY_SIZE
        ram[base + ENEMY_KIND] = kind
        set_word(ram, base + ENEMY_X, x)
        ram[base + ENEMY_Y] = ram[base + ENEMY_HOME_Y] = y
        ram[base + ENEMY_DIRECTION] = 1
        ram[base + ENEMY_TIMER] = ram[base + ENEMY_X_SUB] = 0


def walk(ram: bytearray, stage: Stage, base: int) -> None:
    x, y = word(ram, base + ENEMY_X), ram[base + ENEMY_Y]
    ahead = x + TILE if ram[base + ENEMY_DIRECTION] else x - 1
    if blocks(ram, stage, ahead, y + 8) or not blocks(ram, stage, ahead, y + TILE):
        ram[base + ENEMY_DIRECTION] ^= 1
        return
    carried = ram[base + ENEMY_X_SUB] + WALKER_STEP
    ram[base + ENEMY_X_SUB] = carried & 0xFF
    set_word(ram, base + ENEMY_X, x + (carried >> 8) * (1 if ram[base + ENEMY_DIRECTION] else -1))


def hover(ram: bytearray, base: int) -> None:
    ram[base + ENEMY_TIMER] = (ram[base + ENEMY_TIMER] + 1) % WAVE_STEPS
    ram[base + ENEMY_Y] = ram[base + ENEMY_HOME_Y] + WAVE[ram[base + ENEMY_TIMER]]


def aim(ram: bytearray, base: int, pip: Pip) -> None:
    x = word(ram, base + ENEMY_X)
    ram[base + ENEMY_DIRECTION] = int(pip.left > x)
    ram[base + ENEMY_TIMER] = (ram[base + ENEMY_TIMER] + 1) % TURRET_PERIOD
    if ram[base + ENEMY_TIMER] == 0 and abs(pip.left - x) < TURRET_RANGE:
        speed = SHOT_SPEED if ram[base + ENEMY_DIRECTION] else -SHOT_SPEED
        fire(ram, x + 4, ram[base + ENEMY_Y] + 4, speed, 0)
        signal(ram, SHOOT)


def defeat(ram: bytearray, base: int) -> None:
    x, y = word(ram, base + ENEMY_X), ram[base + ENEMY_Y]
    ram[base + ENEMY_KIND] = 0
    chain(ram, x, y)
    spark(ram, x + 4, y + 4, BOOM)
    shake(ram, DEFEAT_SHAKE)


def touch_orb(ram: bytearray, base: int, pip: Pip) -> None:
    if ram[base + ENEMY_TIMER] or (pip.dash_ready and not pip.dash_timer):
        return
    pip.dash_ready, pip.heat = 1, min(HEAT_MAX, pip.heat + ORB_HEAT)
    ram[base + ENEMY_TIMER] = ORB_RESPAWN
    signal(ram, ORB)
    spark(ram, word(ram, base + ENEMY_X) + 4, ram[base + ENEMY_Y] + 4, STAR)


def boost(pip: Pip) -> None:
    direction = sign(pip.vx) or pip.direction
    pip.vx = direction * min(TOP_SPEED, abs(pip.vx) + KILL_BOOST)
    pip.dash_ready, pip.heat = 1, min(HEAT_MAX, pip.heat + STOMP_HEAT)


def touch_foe(ram: bytearray, base: int, pip: Pip) -> None:
    top = ram[base + ENEMY_Y] + BOXES[ram[base + ENEMY_KIND]][1]
    if pip.blazing or pip.dash_timer:
        boost(pip)
        defeat(ram, base)
        signal(ram, SMASH)
    elif pip.vy > 0 and pip.bottom <= top + STOMP_REACH:
        pip.vy = STOMP_RISE
        boost(pip)
        defeat(ram, base)
        signal(ram, STOMP)
    else:
        hurt(ram, pip)


def touching(ram: bytearray, base: int, pip: Pip) -> bool:
    left, top, width, height = BOXES[ram[base + ENEMY_KIND]]
    return pip.overlaps(word(ram, base + ENEMY_X) + left, ram[base + ENEMY_Y] + top, width, height)


def act(ram: bytearray, stage: Stage, base: int, pip: Pip) -> None:
    kind = ram[base + ENEMY_KIND]
    if kind == WALKER:
        walk(ram, stage, base)
    elif kind == DRONE:
        hover(ram, base)
    elif kind == TURRET:
        aim(ram, base, pip)
    elif ram[base + ENEMY_TIMER]:
        ram[base + ENEMY_TIMER] -= 1


def update_foes(ram: bytearray, stage: Stage, pip: Pip, camera: int) -> None:
    for base in range(ENEMIES, ENEMIES + ENEMY_SLOTS * ENEMY_SIZE, ENEMY_SIZE):
        kind = ram[base + ENEMY_KIND]
        if not kind or abs(word(ram, base + ENEMY_X) - camera - SCREEN_CENTER) > ACTIVE_RANGE:
            continue
        act(ram, stage, base, pip)
        if not touching(ram, base, pip):
            continue
        if kind == ORB_FOE:
            touch_orb(ram, base, pip)
        elif kind in HOSTILE:
            touch_foe(ram, base, pip)
