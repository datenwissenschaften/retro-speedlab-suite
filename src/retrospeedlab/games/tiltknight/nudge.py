from retrospeedlab.games.shared.pad import B
from retrospeedlab.games.shared.ram import Memory, set_word, word
from retrospeedlab.games.tiltknight.ball import Ball
from retrospeedlab.games.tiltknight.codes import NUDGED, TILT_BANNER, TILTED
from retrospeedlab.games.tiltknight.effects import banner, shake, signal
from retrospeedlab.games.tiltknight.layout import NUDGE_WAIT, NUDGES, TILT, TILT_LOCK
from retrospeedlab.games.tiltknight.tuning import (
    COUNT_LIMIT,
    FIELD_MIDDLE,
    NUDGE_COOLDOWN,
    NUDGE_SIDE,
    NUDGE_TILT,
    NUDGE_UP,
    SUB,
    TILT_LIMIT,
    TILT_LOCK_FRAMES,
)

NUDGE_SHAKE = 4


def tilted(ram: Memory) -> bool:
    return bool(ram[TILT_LOCK])


def cool_down(ram: bytearray) -> None:
    for address in (NUDGE_WAIT, TILT, TILT_LOCK):
        ram[address] = max(0, ram[address] - 1)


def nudge(ram: bytearray, ball: Ball, pressed: int) -> None:
    if not pressed & B or ram[NUDGE_WAIT] or tilted(ram):
        return
    ball.vy -= NUDGE_UP
    ball.vx += NUDGE_SIDE if ball.x < FIELD_MIDDLE * SUB else -NUDGE_SIDE
    ball.cap()
    ram[NUDGE_WAIT] = NUDGE_COOLDOWN
    ram[TILT] = min(TILT_LIMIT + 1, ram[TILT] + NUDGE_TILT)
    set_word(ram, NUDGES, min(COUNT_LIMIT, word(ram, NUDGES) + 1))
    shake(ram, NUDGE_SHAKE)
    signal(ram, NUDGED)
    if ram[TILT] > TILT_LIMIT:
        ram[TILT], ram[TILT_LOCK] = 0, TILT_LOCK_FRAMES
        signal(ram, TILTED)
        banner(ram, TILT_BANNER, 0)
