from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.sluicewell.layout import BAG, BAG_LEFT, BAG_RNG, QUEUE
from retrospeedlab.games.sluicewell.stones import STONE_KINDS
from retrospeedlab.games.sluicewell.tuning import COLUMNS, QUEUE_LENGTH


def refill(ram: bytearray) -> None:
    kinds = list(range(STONE_KINDS))
    for index in range(STONE_KINDS - 1, 0, -1):
        other = next_random(ram, BAG_RNG) % (index + 1)
        kinds[index], kinds[other] = kinds[other], kinds[index]
    ram[BAG : BAG + STONE_KINDS] = bytes(kinds)
    ram[BAG_LEFT] = STONE_KINDS


def draw_kind(ram: bytearray) -> int:
    if not ram[BAG_LEFT]:
        refill(ram)
    ram[BAG_LEFT] -= 1
    return ram[BAG + ram[BAG_LEFT]]


def shuffle_in(ram: bytearray, seed: int) -> None:
    set_word(ram, BAG_RNG, seed)
    ram[BAG_LEFT] = 0
    for offset in range(QUEUE_LENGTH):
        ram[QUEUE + offset] = draw_kind(ram)


def next_kind(ram: bytearray) -> int:
    kind = ram[QUEUE]
    for offset in range(QUEUE_LENGTH - 1):
        ram[QUEUE + offset] = ram[QUEUE + offset + 1]
    ram[QUEUE + QUEUE_LENGTH - 1] = draw_kind(ram)
    return kind


def surge_gap(ram: bytearray) -> int:
    return next_random(ram, BAG_RNG) % COLUMNS
