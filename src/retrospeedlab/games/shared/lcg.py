from retrospeedlab.games.shared.ram import set_word, word

MULTIPLIER = 0x41C5
INCREMENT = 0x3039
MASK = 0xFFFF
HIGH_SHIFT = 8


def next_random(ram: bytearray, address: int) -> int:
    state = (word(ram, address) * MULTIPLIER + INCREMENT) & MASK
    set_word(ram, address, state)
    return state >> HIGH_SHIFT
