from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.tiltknight.codes import CONFETTI, GLINT, LIGHT, LIT_BANNER, OPEN_BANNER, OPENED
from retrospeedlab.games.tiltknight.effects import banner, burst, signal
from retrospeedlab.games.tiltknight.layout import LIT, TARGET_FLASH, TARGET_SLOTS
from retrospeedlab.games.tiltknight.stage import current_playfield
from retrospeedlab.games.tiltknight.tuning import FLASH_FRAMES


def lit_count(ram: Memory) -> int:
    return bin(ram[LIT]).count("1")


def gate_open(ram: Memory) -> bool:
    playfield = current_playfield(ram)
    return bool(playfield.targets) and ram[LIT] & playfield.full == playfield.full


def next_shield(lit: int) -> int:
    return (~lit & lit + 1).bit_length() - 1


def light(ram: bytearray, index: int, spot: tuple[int, int]) -> None:
    slot = index % TARGET_SLOTS
    ram[TARGET_FLASH + slot] = FLASH_FRAMES
    if slot != next_shield(ram[LIT]) or gate_open(ram):
        return
    bit = 1 << slot
    ram[LIT] |= bit
    signal(ram, LIGHT)
    burst(ram, spot, GLINT, 6, 2)
    if gate_open(ram):
        signal(ram, OPENED)
        banner(ram, OPEN_BANNER, 0)
        burst(ram, spot, CONFETTI, 10, 3)
    else:
        banner(ram, LIT_BANNER, lit_count(ram))
