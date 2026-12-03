from retrospeedlab.games.embercairn.codes import HURT, LOSS, SNUFF
from retrospeedlab.games.embercairn.effects import popup, shake, signal
from retrospeedlab.games.embercairn.embers import spill
from retrospeedlab.games.embercairn.layout import (
    DASH_TIMER,
    HERO_X,
    INVULNERABLE,
    KNOCK_DX,
    KNOCK_DY,
    KNOCK_TIMER,
    MODE,
    MODE_TIMER,
    WARMTH,
)
from retrospeedlab.games.embercairn.motion import point_at, sign
from retrospeedlab.games.embercairn.tuning import HURT_FRAMES, KNOCK_FRAMES, SNUFF_FRAMES
from retrospeedlab.games.shared.ram import Memory

HURT_SHAKE = 8
SNUFF_SHAKE = 16
BYTE = 0xFF


def hero_point(ram: Memory) -> tuple[int, int]:
    return point_at(ram, HERO_X)


def shielded(ram: Memory) -> bool:
    return bool(ram[INVULNERABLE] or ram[DASH_TIMER])


def knock(ram: bytearray, x: int, y: int) -> None:
    hx, hy = hero_point(ram)
    dx, dy = sign(hx - x), sign(hy - y)
    ram[KNOCK_DX], ram[KNOCK_DY] = dx & BYTE, dy & BYTE
    ram[KNOCK_TIMER] = KNOCK_FRAMES if dx or dy else 0


def hurt(ram: bytearray, x: int, y: int) -> None:
    if shielded(ram):
        return
    ram[WARMTH] = max(0, ram[WARMTH] - 1)
    ram[INVULNERABLE] = HURT_FRAMES
    hx, hy = hero_point(ram)
    knock(ram, x, y)
    spill(ram, hx, hy)
    popup(ram, hx, hy - 12, LOSS, 1)
    signal(ram, HURT)
    shake(ram, HURT_SHAKE)
    if not ram[WARMTH]:
        ram[MODE], ram[MODE_TIMER] = SNUFF, SNUFF_FRAMES
        shake(ram, SNUFF_SHAKE)
