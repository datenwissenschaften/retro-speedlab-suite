from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.windrung.codes import GUST, GUST_BANNER
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.effects import banner, signal
from retrospeedlab.games.windrung.layout import GUST_LAYER, GUST_RNG, GUST_SIGN, GUST_TIMER, GUST_WAIT
from retrospeedlab.games.windrung.tuning import (
    GUST_FIRST_WAIT,
    GUST_FRAMES,
    GUST_GAP,
    GUST_GAP_SPREAD,
    GUST_WARN,
    LAYERS,
)

ROLL_RANGE = 256
SIGN_SHIFT = 7


def calm_gusts(ram: bytearray) -> None:
    ram[GUST_TIMER], ram[GUST_WAIT] = 0, GUST_FIRST_WAIT


def gust_blowing(ram: Memory) -> bool:
    return 0 < ram[GUST_TIMER] <= GUST_FRAMES


def gust_warning(ram: Memory) -> bool:
    return ram[GUST_TIMER] > GUST_FRAMES


def gust_push(ram: Memory, course: Course, layer: int) -> int:
    if not gust_blowing(ram) or ram[GUST_LAYER] != layer:
        return 0
    return course.gust if ram[GUST_SIGN] else -course.gust


def roll_gust(ram: bytearray) -> None:
    roll = next_random(ram, GUST_RNG)
    ram[GUST_LAYER], ram[GUST_SIGN] = roll % LAYERS, roll >> SIGN_SHIFT & 1
    ram[GUST_TIMER] = GUST_WARN + GUST_FRAMES
    ram[GUST_WAIT] = GUST_GAP + next_random(ram, GUST_RNG) * GUST_GAP_SPREAD // ROLL_RANGE


def tick_gust(ram: bytearray, course: Course) -> None:
    if not course.gust:
        return
    if ram[GUST_TIMER]:
        ram[GUST_TIMER] -= 1
        if ram[GUST_TIMER] == GUST_FRAMES:
            signal(ram, GUST)
            banner(ram, GUST_BANNER, ram[GUST_LAYER] % LAYERS)
        return
    if ram[GUST_WAIT]:
        ram[GUST_WAIT] -= 1
        return
    roll_gust(ram)
