from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.sumspire.glub import Glub
from retrospeedlab.games.sumspire.harm import hurt
from retrospeedlab.games.sumspire.layout import WAVE_DIRECTION, WAVE_SIZE, WAVE_SLOTS, WAVE_TIMER, WAVE_X, WAVES
from retrospeedlab.games.sumspire.tuning import SCREEN_WIDTH, TILE, VIEW_HEIGHT

NO_WAVE, WAVE_LEFT, WAVE_RIGHT = 0, 1, 2
WAVE_SPEED = 3
WAVE_HALF_WIDTH = 6
WAVE_HEIGHT = 10
WAVE_SPREAD = 20
WAVE_VALUE = 0
GROUND = VIEW_HEIGHT - TILE


def wave_bases() -> range:
    return range(WAVES, WAVES + WAVE_SLOTS * WAVE_SIZE, WAVE_SIZE)


def launch_waves(ram: bytearray, x: int) -> None:
    free = [base for base in wave_bases() if not ram[base + WAVE_DIRECTION]]
    for base, (direction, offset) in zip(free, ((WAVE_LEFT, -WAVE_SPREAD), (WAVE_RIGHT, WAVE_SPREAD))):
        ram[base + WAVE_DIRECTION], ram[base + WAVE_TIMER] = direction, 0
        set_word(ram, base + WAVE_X, x + offset)


def wave_rect(ram: bytes | bytearray, base: int) -> tuple[int, int, int, int]:
    return word(ram, base + WAVE_X) - WAVE_HALF_WIDTH, GROUND - WAVE_HEIGHT, 2 * WAVE_HALF_WIDTH, WAVE_HEIGHT


def update_waves(ram: bytearray, glub: Glub) -> None:
    for base in wave_bases():
        direction = ram[base + WAVE_DIRECTION]
        if not direction:
            continue
        x = word(ram, base + WAVE_X) + (WAVE_SPEED if direction == WAVE_RIGHT else -WAVE_SPEED)
        ram[base + WAVE_TIMER] = (ram[base + WAVE_TIMER] + 1) & 0xFF
        if not TILE <= x <= SCREEN_WIDTH - TILE:
            ram[base + WAVE_DIRECTION] = NO_WAVE
            continue
        set_word(ram, base + WAVE_X, x)
        if glub.overlaps(*wave_rect(ram, base)):
            hurt(ram, glub, x, WAVE_VALUE)
