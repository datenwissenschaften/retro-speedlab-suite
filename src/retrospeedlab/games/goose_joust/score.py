from retrospeedlab.games.goose_joust.layout import SCORE
from retrospeedlab.games.goose_joust.tuning import COUNT_LIMIT, SCORE_LIMIT
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word


def add_score(ram: bytearray, points: int) -> None:
    set_triple(ram, SCORE, min(SCORE_LIMIT, triple(ram, SCORE) + points))


def count_up(ram: bytearray, address: int) -> None:
    set_word(ram, address, min(COUNT_LIMIT, word(ram, address) + 1))
