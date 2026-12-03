from retrospeedlab.games.keytooth.body import DIRECTIONS, point_at
from retrospeedlab.games.keytooth.codes import BREAK, CHIP, GUARD, HURT, SHATTER
from retrospeedlab.games.keytooth.effects import LOSS, SHIELD, burst, popup, shake, signal
from retrospeedlab.games.keytooth.layout import (
    DASH_TIMER,
    FACING,
    GUARDED,
    HERO_X,
    HERO_Y,
    INVULNERABLE,
    KNOCK_DX,
    KNOCK_DY,
    KNOCK_TIMER,
    MODE,
    MODE_TIMER,
    SHATTERS,
    TEETH,
)
from retrospeedlab.games.keytooth.tuning import HURT_FRAMES, KNOCK_FRAMES, SHATTER_FRAMES
from retrospeedlab.games.shared.ram import Memory

HURT_SHAKE = 8
SHATTER_SHAKE = 16
CHIP_SPREAD = 6
POPUP_RISE = 14
BYTE = 0xFF


def hero_point(ram: Memory) -> tuple[int, int]:
    return point_at(ram, HERO_X, HERO_Y)


def shielded(ram: Memory) -> bool:
    return bool(ram[INVULNERABLE] or ram[DASH_TIMER])


def sign(value: int) -> int:
    return (value > 0) - (value < 0)


def knock(ram: bytearray, source_x: int, source_y: int, frames: int) -> None:
    x, y = hero_point(ram)
    dx, dy = sign(x - source_x), sign(y - source_y)
    if not dx and not dy:
        dx, dy = (-step for step in DIRECTIONS[ram[FACING]])
    ram[INVULNERABLE], ram[KNOCK_TIMER] = frames, KNOCK_FRAMES
    ram[KNOCK_DX], ram[KNOCK_DY] = dx & BYTE, dy & BYTE


def shatter(ram: bytearray) -> None:
    x, y = hero_point(ram)
    ram[MODE], ram[MODE_TIMER] = SHATTER, SHATTER_FRAMES
    ram[SHATTERS] = min(BYTE, ram[SHATTERS] + 1)
    burst(ram, x, y, CHIP, CHIP_SPREAD)
    burst(ram, x, y, CHIP, CHIP_SPREAD * 2)
    shake(ram, SHATTER_SHAKE)
    signal(ram, BREAK)


def hurt(ram: bytearray, source_x: int, source_y: int) -> None:
    if shielded(ram):
        return
    x, y = hero_point(ram)
    if ram[GUARDED]:
        ram[GUARDED] = 0
        knock(ram, source_x, source_y, HURT_FRAMES // 2)
        popup(ram, x, y - POPUP_RISE, SHIELD)
        signal(ram, GUARD)
        return
    if not ram[TEETH]:
        shatter(ram)
        return
    ram[TEETH] -= 1
    knock(ram, source_x, source_y, HURT_FRAMES)
    popup(ram, x, y - POPUP_RISE, LOSS)
    burst(ram, x, y, CHIP, CHIP_SPREAD)
    shake(ram, HURT_SHAKE)
    signal(ram, HURT)
