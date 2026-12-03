from retrospeedlab.games.deepset.body import hero_pixel
from retrospeedlab.games.deepset.codes import CHIME, GLINT
from retrospeedlab.games.deepset.effects import burst, signal
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.layout import CHECK_X, CHECK_Y, LANTERNS_LIT
from retrospeedlab.games.deepset.terrain import bit, set_bit
from retrospeedlab.games.deepset.tuning import HERO_HEIGHT, HERO_WIDTH
from retrospeedlab.games.shared.ram import Memory, set_word


def lit(ram: Memory, index: int) -> bool:
    return bit(ram, LANTERNS_LIT, index)


def light_lanterns(ram: bytearray, depth: Depth) -> None:
    hero_y = hero_pixel(ram)[1]
    for index, (x, y) in enumerate(depth.lanterns):
        if lit(ram, index) or hero_y <= y:
            continue
        set_bit(ram, LANTERNS_LIT, index, True)
        set_word(ram, CHECK_X, x - HERO_WIDTH // 2)
        set_word(ram, CHECK_Y, y - HERO_HEIGHT // 2)
        signal(ram, CHIME)
        burst(ram, (x, y), GLINT, 10, 10)
