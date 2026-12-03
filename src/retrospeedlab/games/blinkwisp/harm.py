from retrospeedlab.games.blinkwisp.body import hero_center
from retrospeedlab.games.blinkwisp.codes import DYING, FALL, HURT
from retrospeedlab.games.blinkwisp.effects import shake, signal
from retrospeedlab.games.blinkwisp.layout import (
    BLINK_GLOW,
    DEATHS,
    HEALTH,
    INVULNERABLE,
    KNOCK_DX,
    KNOCK_DY,
    KNOCK_TIMER,
    MODE,
    MODE_TIMER,
)
from retrospeedlab.games.blinkwisp.tuning import DYING_FRAMES, HURT_FRAMES, KNOCK_FRAMES

HURT_SHAKE = 8


def die(ram: bytearray, event: int) -> None:
    if ram[MODE] == DYING:
        return
    ram[MODE], ram[MODE_TIMER] = DYING, DYING_FRAMES
    ram[DEATHS] = min(255, ram[DEATHS] + 1)
    shake(ram, HURT_SHAKE)
    signal(ram, event)


def fall(ram: bytearray) -> None:
    die(ram, FALL)


def shielded(ram: bytes | bytearray) -> bool:
    return bool(ram[INVULNERABLE] or ram[BLINK_GLOW])


def sign(value: int) -> int:
    return (value > 0) - (value < 0)


def hurt(ram: bytearray, source_x: int, source_y: int) -> None:
    if shielded(ram):
        return
    ram[HEALTH] = max(0, ram[HEALTH] - 1)
    if not ram[HEALTH]:
        die(ram, HURT)
        return
    x, y = hero_center(ram)
    ram[INVULNERABLE], ram[KNOCK_TIMER] = HURT_FRAMES, KNOCK_FRAMES
    ram[KNOCK_DX], ram[KNOCK_DY] = sign(x - source_x) & 0xFF, sign(y - source_y) & 0xFF
    shake(ram, HURT_SHAKE)
    signal(ram, HURT)
