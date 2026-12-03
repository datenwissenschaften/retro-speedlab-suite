from retrospeedlab.games.deepset.codes import ENCASED, SOLIDS
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.layout import FOE_SIZE, FOE_STATE, FOE_X, FOE_Y, FOES, HERO_X, HERO_Y
from retrospeedlab.games.deepset.terrain import box_codes, ledge_top
from retrospeedlab.games.deepset.tuning import BLOCK_WIDTH, HERO_HEIGHT, HERO_WIDTH, SUBPIXELS
from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, signed_word, triple, word

BLOCK_LEFT = 1
NEAR = 32

Box = tuple[int, int, int, int]


def hero_pixel(ram: Memory) -> tuple[int, int]:
    return signed_word(ram, HERO_X) // SUBPIXELS, triple(ram, HERO_Y) // SUBPIXELS


def place_hero(ram: bytearray, x: int, y: int) -> None:
    set_word(ram, HERO_X, x * SUBPIXELS)
    set_triple(ram, HERO_Y, y * SUBPIXELS)


def hero_box(ram: Memory) -> Box:
    x, y = hero_pixel(ram)
    return x, y, HERO_WIDTH, HERO_HEIGHT


def hero_center(ram: Memory) -> tuple[int, int]:
    x, y = hero_pixel(ram)
    return x + HERO_WIDTH // 2, y + HERO_HEIGHT // 2


def overlaps(a: Box, b: Box) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def solid_box(ram: Memory, depth: Depth, x: int, y: int) -> bool:
    return bool(box_codes(ram, depth, (x, y, HERO_WIDTH, HERO_HEIGHT)) & SOLIDS)


def block_spot(ram: Memory, slot: int) -> tuple[int, int]:
    base = FOES + slot * FOE_SIZE
    return word(ram, base + FOE_X) - BLOCK_LEFT, word(ram, base + FOE_Y)


def encased_near(ram: Memory, depth: Depth, y: int) -> list[int]:
    return [slot for slot in depth.nearby(y, NEAR) if ram[FOES + slot * FOE_SIZE + FOE_STATE] == ENCASED]


def block_under(ram: Memory, depth: Depth, x: int, foot: int) -> int | None:
    for slot in encased_near(ram, depth, foot):
        left, top = block_spot(ram, slot)
        if top == foot and x < left + BLOCK_WIDTH and left < x + HERO_WIDTH:
            return slot
    return None


def blocked_below(ram: Memory, depth: Depth, x: int, y: int) -> bool:
    foot = y + HERO_HEIGHT
    if solid_box(ram, depth, x, y + 1) or ledge_top(ram, depth, x, HERO_WIDTH, foot):
        return True
    return block_under(ram, depth, x, foot) is not None
