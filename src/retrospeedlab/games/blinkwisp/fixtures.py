from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.codes import ASH, EMBER, FLIP, GLINT, LIGHT, SCORCH
from retrospeedlab.games.blinkwisp.effects import burst, feat, shake, signal
from retrospeedlab.games.blinkwisp.grid import cell_center
from retrospeedlab.games.blinkwisp.layout import BROKEN, FLIPPED, LIT
from retrospeedlab.games.shared.ram import set_word, word

LIGHT_POINTS = 100
SCORCH_POINTS = 50
FLIP_POINTS = 20
SCORCH_SHAKE = 6
SPREAD = 5


def is_lit(ram: bytes | bytearray, room: Room, cell: int) -> bool:
    return bool(word(ram, LIT) >> room.brazier_index(cell) & 1)


def light(ram: bytearray, room: Room, cell: int) -> None:
    if is_lit(ram, room, cell):
        return
    set_word(ram, LIT, word(ram, LIT) | 1 << room.brazier_index(cell))
    x, y = cell_center(cell)
    burst(ram, x, y - 4, EMBER, SPREAD)
    signal(ram, LIGHT)
    feat(ram, x, y - 12, LIGHT_POINTS)


def scorch(ram: bytearray, room: Room, cell: int) -> None:
    set_word(ram, BROKEN, word(ram, BROKEN) | 1 << room.timber_index(cell))
    x, y = cell_center(cell)
    burst(ram, x, y, ASH, SPREAD)
    shake(ram, SCORCH_SHAKE)
    signal(ram, SCORCH)
    feat(ram, x, y - 8, SCORCH_POINTS)


def flip(ram: bytearray, cell: int) -> None:
    ram[FLIPPED] ^= 1
    x, y = cell_center(cell)
    burst(ram, x, y, GLINT, SPREAD)
    signal(ram, FLIP)
    feat(ram, x, y - 8, FLIP_POINTS)


def all_lit(ram: bytes | bytearray, room: Room) -> bool:
    return word(ram, LIT) == (1 << len(room.braziers)) - 1
