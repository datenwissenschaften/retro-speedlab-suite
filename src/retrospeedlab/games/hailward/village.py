from retrospeedlab.games.hailward.codes import CRASH, SPARK
from retrospeedlab.games.hailward.effects import burst, shake, signal
from retrospeedlab.games.hailward.layout import LIGHT_MASK, VILLAGE_FLASH
from retrospeedlab.games.hailward.tuning import HIT_FLASH_FRAMES

WINDOWS = ((6, 170), (15, 170), (19, 188), (28, 188), (64, 172), (71, 172), (83, 182), (89, 182))
ALL_LIT = (1 << len(WINDOWS)) - 1
HIT_SHAKE = 4


def lit_windows(mask: int) -> list[int]:
    return [index for index in range(len(WINDOWS)) if mask >> index & 1]


def nearest_window(mask: int, x: int) -> int:
    return min(lit_windows(mask), key=lambda index: (abs(WINDOWS[index][0] - x), index))


def hit_village(ram: bytearray, x: int, damage: int) -> None:
    for _ in range(damage):
        if not ram[LIGHT_MASK]:
            return
        window = nearest_window(ram[LIGHT_MASK], x)
        ram[LIGHT_MASK] &= ~(1 << window) & ALL_LIT
        burst(ram, SPARK, WINDOWS[window], 6, 6)
    ram[VILLAGE_FLASH] = HIT_FLASH_FRAMES
    signal(ram, CRASH)
    shake(ram, HIT_SHAKE)
