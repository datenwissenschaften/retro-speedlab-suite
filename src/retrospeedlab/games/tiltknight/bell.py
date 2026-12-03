from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.tiltknight.ball import Ball
from retrospeedlab.games.tiltknight.codes import BELL_BANNER, BELL_HIT, GLINT, KNOCK, SPARK
from retrospeedlab.games.tiltknight.effects import banner, burst, shake, signal
from retrospeedlab.games.tiltknight.layout import BELL_DIR, BELL_FLASH, BELL_HP, BELL_X, LIT
from retrospeedlab.games.tiltknight.targets import gate_open
from retrospeedlab.games.tiltknight.tuning import (
    BALL_RADIUS,
    BELL_FLASH_FRAMES,
    BELL_KICK,
    BELL_LEFT,
    BELL_MAX_HP,
    BELL_PHASE,
    BELL_RADIUS,
    BELL_RIGHT,
    BELL_Y,
    SHAKE_FRAMES,
    SUB,
)

BELL_REACH = (BALL_RADIUS + BELL_RADIUS) * SUB
ANGRY_HP = BELL_MAX_HP // 2
RIGHTWARD, LEFTWARD = 0, 1


def wake_bell(ram: bytearray) -> None:
    ram[BELL_X], ram[BELL_DIR], ram[BELL_HP], ram[BELL_FLASH] = (BELL_LEFT + BELL_RIGHT) // 2, RIGHTWARD, BELL_MAX_HP, 0


def bell_pace(ram: Memory) -> int:
    return 2 if ram[BELL_HP] <= ANGRY_HP else 1


def step_bell(ram: bytearray) -> None:
    ram[BELL_FLASH] = max(0, ram[BELL_FLASH] - 1)
    pace = bell_pace(ram)
    x = ram[BELL_X] + (pace if ram[BELL_DIR] == RIGHTWARD else -pace)
    if not BELL_LEFT <= x <= BELL_RIGHT:
        ram[BELL_DIR] ^= 1
        x = max(BELL_LEFT, min(BELL_RIGHT, x))
    ram[BELL_X] = x


def touch_bell(ram: bytearray, ball: Ball) -> None:
    normal = ball.push((ram[BELL_X] * SUB, BELL_Y * SUB), BELL_REACH)
    if normal is None:
        return
    ball.launch(normal, BELL_KICK)
    if ram[BELL_FLASH] or not ram[BELL_HP]:
        return
    if not gate_open(ram):
        ram[BELL_FLASH] = BELL_FLASH_FRAMES // 2
        signal(ram, KNOCK)
        return
    ram[BELL_HP] -= 1
    if ram[BELL_HP] % BELL_PHASE == 0:
        ram[LIT] = 0
    ram[BELL_FLASH] = BELL_FLASH_FRAMES
    spot = ram[BELL_X], BELL_Y
    burst(ram, spot, SPARK, 8, 3)
    burst(ram, spot, GLINT, 4, 2)
    shake(ram, SHAKE_FRAMES)
    signal(ram, BELL_HIT)
    banner(ram, BELL_BANNER, ram[BELL_HP])
