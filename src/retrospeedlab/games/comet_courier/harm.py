from retrospeedlab.games.comet_courier.codes import DIE, DYING, HURT
from retrospeedlab.games.comet_courier.effects import shake, signal
from retrospeedlab.games.comet_courier.layout import HEALTH, MODE, MODE_TIMER
from retrospeedlab.games.comet_courier.pip import Pip
from retrospeedlab.games.comet_courier.tuning import DYING_FRAMES, INVULNERABLE_FRAMES, KNOCKBACK_RISE, KNOCKBACK_SPEED

HURT_SHAKE = 8
DEATH_SHAKE = 14


def die(ram: bytearray, pip: Pip) -> None:
    ram[HEALTH] = 0
    ram[MODE], ram[MODE_TIMER] = DYING, DYING_FRAMES
    pip.vx = pip.vy = pip.heat = pip.dash_timer = 0
    signal(ram, DIE)
    shake(ram, DEATH_SHAKE)


def hurt(ram: bytearray, pip: Pip) -> None:
    if pip.invulnerable:
        return
    if ram[HEALTH] <= 1:
        die(ram, pip)
        return
    ram[HEALTH] -= 1
    pip.invulnerable, pip.heat, pip.dash_timer = INVULNERABLE_FRAMES, 0, 0
    pip.vx, pip.vy = -pip.direction * KNOCKBACK_SPEED, KNOCKBACK_RISE
    signal(ram, HURT)
    shake(ram, HURT_SHAKE)
