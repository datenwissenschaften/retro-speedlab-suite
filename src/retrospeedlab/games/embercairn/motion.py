from retrospeedlab.games.embercairn.tuning import ARENA_HEIGHT, ARENA_WIDTH, EDGE, SUBPIXELS
from retrospeedlab.games.shared.ram import Memory, set_word, word

DIRECTIONS = ((0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1))
LOW = EDGE * SUBPIXELS
HIGH_X = (ARENA_WIDTH - EDGE) * SUBPIXELS
HIGH_Y = (ARENA_HEIGHT - EDGE) * SUBPIXELS
DIAGONAL_SHARE = 70
PERCENT = 100


def sign(value: int) -> int:
    return (value > 0) - (value < 0)


def point_at(ram: Memory, address: int) -> tuple[int, int]:
    return word(ram, address) // SUBPIXELS, word(ram, address + 2) // SUBPIXELS


def put(ram: bytearray, address: int, x: int, y: int) -> None:
    set_word(ram, address, max(LOW, min(HIGH_X, x * SUBPIXELS)))
    set_word(ram, address + 2, max(LOW, min(HIGH_Y, y * SUBPIXELS)))


def settle(ram: bytearray, address: int, sub_x: int, sub_y: int) -> tuple[int, int]:
    sub_x, sub_y = max(LOW, min(HIGH_X, sub_x)), max(LOW, min(HIGH_Y, sub_y))
    set_word(ram, address, sub_x)
    set_word(ram, address + 2, sub_y)
    return sub_x // SUBPIXELS, sub_y // SUBPIXELS


def shove(ram: bytearray, address: int, dx: int, dy: int) -> None:
    settle(ram, address, word(ram, address) + dx, word(ram, address + 2) + dy)


def scaled(dx: int, dy: int, speed: int) -> tuple[int, int]:
    if dx and dy:
        speed = speed * DIAGONAL_SHARE // PERCENT
    return dx * speed, dy * speed


def heading(dx: int, dy: int) -> int:
    step = (sign(dx), sign(dy))
    return DIRECTIONS.index(step) if step in DIRECTIONS else 0
