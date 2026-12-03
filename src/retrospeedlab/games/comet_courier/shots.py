from retrospeedlab.games.comet_courier.codes import SMASH, STAR
from retrospeedlab.games.comet_courier.effects import signal, spark
from retrospeedlab.games.comet_courier.harm import hurt
from retrospeedlab.games.comet_courier.layout import (
    SHOT_ACTIVE,
    SHOT_SIZE,
    SHOT_SLOTS,
    SHOT_VX,
    SHOT_VY,
    SHOT_X,
    SHOT_Y,
    SHOTS,
)
from retrospeedlab.games.comet_courier.pip import Pip
from retrospeedlab.games.comet_courier.stages import Stage
from retrospeedlab.games.comet_courier.terrain import blocks
from retrospeedlab.games.comet_courier.tuning import VIEW_HEIGHT
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

SHOT_BOX = 6
SHOT_INSET = 1
SHOT_RANGE = 176
SCREEN_CENTER = 128


def fire(ram: bytearray, x: int, y: int, vx: int, vy: int) -> None:
    for base in range(SHOTS, SHOTS + SHOT_SLOTS * SHOT_SIZE, SHOT_SIZE):
        if ram[base + SHOT_ACTIVE]:
            continue
        ram[base + SHOT_ACTIVE] = 1
        set_word(ram, base + SHOT_X, x)
        ram[base + SHOT_Y] = y
        set_byte(ram, base + SHOT_VX, vx)
        set_byte(ram, base + SHOT_VY, vy)
        return


def fly(ram: bytearray, stage: Stage, base: int, camera: int) -> bool:
    x = word(ram, base + SHOT_X) + signed_byte(ram, base + SHOT_VX)
    y = ram[base + SHOT_Y] + signed_byte(ram, base + SHOT_VY)
    gone = abs(x - camera - SCREEN_CENTER) > SHOT_RANGE or not 0 <= y < VIEW_HEIGHT or blocks(ram, stage, x + 3, y + 3)
    set_word(ram, base + SHOT_X, max(0, x))
    ram[base + SHOT_Y] = max(0, min(255, y))
    return not gone


def update_shots(ram: bytearray, stage: Stage, pip: Pip, camera: int) -> None:
    for base in range(SHOTS, SHOTS + SHOT_SLOTS * SHOT_SIZE, SHOT_SIZE):
        if not ram[base + SHOT_ACTIVE]:
            continue
        if not fly(ram, stage, base, camera):
            ram[base + SHOT_ACTIVE] = 0
            continue
        x, y = word(ram, base + SHOT_X), ram[base + SHOT_Y]
        if not pip.overlaps(x + SHOT_INSET, y + SHOT_INSET, SHOT_BOX, SHOT_BOX):
            continue
        ram[base + SHOT_ACTIVE] = 0
        if pip.blazing:
            spark(ram, x, y, STAR)
            signal(ram, SMASH)
        else:
            hurt(ram, pip)
