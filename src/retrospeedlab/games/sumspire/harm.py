from retrospeedlab.games.sumspire.codes import CLASH, DIE, DYING, EVEN, HURT, TOO_STRONG
from retrospeedlab.games.sumspire.effects import popup, shake, signal
from retrospeedlab.games.sumspire.glub import Glub
from retrospeedlab.games.sumspire.layout import HEALTH, MODE, MODE_TIMER
from retrospeedlab.games.sumspire.tuning import (
    CLASH_FRAMES,
    CLASH_RISE,
    CLASH_SPEED,
    DYING_FRAMES,
    INVULNERABLE_FRAMES,
    KNOCKBACK_RISE,
    KNOCKBACK_SPEED,
)

HURT_SHAKE = 8
DEATH_SHAKE = 16
POPUP_LIFT = 10


def away(glub: Glub, source_x: int) -> int:
    return 1 if glub.center_x >= source_x else -1


def knock(glub: Glub, source_x: int, speed: int, rise: int) -> None:
    glub.vx, glub.vy = away(glub, source_x) * speed, -rise
    glub.lunge_timer = glub.grounded = 0


def die(ram: bytearray, glub: Glub) -> None:
    ram[HEALTH] = 0
    ram[MODE], ram[MODE_TIMER] = DYING, DYING_FRAMES
    glub.vx = glub.lunge_timer = 0
    glub.vy = -KNOCKBACK_RISE
    signal(ram, DIE)
    shake(ram, DEATH_SHAKE)


def hurt(ram: bytearray, glub: Glub, source_x: int, value: int) -> None:
    if glub.invulnerable:
        return
    popup(ram, glub.center_x, glub.top - POPUP_LIFT, value, TOO_STRONG)
    if ram[HEALTH] <= 1:
        die(ram, glub)
        return
    ram[HEALTH] -= 1
    glub.invulnerable = INVULNERABLE_FRAMES
    knock(glub, source_x, KNOCKBACK_SPEED, KNOCKBACK_RISE)
    signal(ram, HURT)
    shake(ram, HURT_SHAKE)


def clash(ram: bytearray, glub: Glub, source_x: int, value: int) -> None:
    if glub.invulnerable:
        return
    glub.invulnerable = CLASH_FRAMES
    knock(glub, source_x, CLASH_SPEED, CLASH_RISE)
    popup(ram, glub.center_x, glub.top - POPUP_LIFT, value, EVEN)
    signal(ram, CLASH)
