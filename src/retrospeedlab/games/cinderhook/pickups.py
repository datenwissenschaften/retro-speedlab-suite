from retrospeedlab.games.cinderhook.codes import LIGHT, POP_FUSE, POP_LIT, SPARK, SPOOL, STAR
from retrospeedlab.games.cinderhook.effects import burst, popup, signal
from retrospeedlab.games.cinderhook.layout import (
    CHECK_INDEX,
    CHECK_SPOOLS,
    CHECK_X,
    CHECK_Y,
    LIT,
    SPOOL_BYTES,
    SPOOLS,
    WICK,
)
from retrospeedlab.games.cinderhook.motion import hero_pixel
from retrospeedlab.games.cinderhook.terrain import HALF, Brazier, Course
from retrospeedlab.games.cinderhook.tuning import BRAZIER_REACH, HERO_HALF_HEIGHT, SPOOL_REACH, TILE, WICK_MAX
from retrospeedlab.games.shared.ram import Memory, set_word, word

FLAME_HEIGHT = 12


def spool_taken(ram: Memory, index: int) -> bool:
    return bool(ram[SPOOLS + index // 8] >> index % 8 & 1)


def lit(ram: Memory, index: int) -> bool:
    return bool(word(ram, LIT) >> index & 1)


def brazier_spot(brazier: Brazier) -> tuple[int, int]:
    return brazier.x * TILE + HALF, brazier.y * TILE


def collect_spools(ram: bytearray, course: Course) -> None:
    x, y = hero_pixel(ram)
    for index, spool in enumerate(course.spools):
        center = (spool.x * TILE + HALF, spool.y * TILE + HALF)
        if spool_taken(ram, index) or abs(center[0] - x) > SPOOL_REACH or abs(center[1] - y) > SPOOL_REACH:
            continue
        ram[SPOOLS + index // 8] |= 1 << index % 8
        set_word(ram, WICK, WICK_MAX)
        popup(ram, POP_FUSE, 0, (center[0], center[1] - 12))
        signal(ram, SPOOL)
        burst(ram, center, SPARK, 8, 10)


def light(ram: bytearray, index: int, brazier: Brazier) -> None:
    x, top = brazier_spot(brazier)
    set_word(ram, LIT, word(ram, LIT) | 1 << index)
    set_word(ram, CHECK_X, x)
    set_word(ram, CHECK_Y, top - HERO_HALF_HEIGHT)
    ram[CHECK_INDEX] = index
    ram[CHECK_SPOOLS : CHECK_SPOOLS + SPOOL_BYTES] = ram[SPOOLS : SPOOLS + SPOOL_BYTES]
    popup(ram, POP_LIT, 0, (x, top - FLAME_HEIGHT - 14))
    signal(ram, LIGHT)
    burst(ram, (x, top - FLAME_HEIGHT), STAR, 14, 14)


def light_braziers(ram: bytearray, course: Course) -> None:
    x = hero_pixel(ram)[0]
    for index, brazier in enumerate(course.braziers):
        if x + BRAZIER_REACH < brazier_spot(brazier)[0]:
            return
        if not lit(ram, index):
            light(ram, index, brazier)
