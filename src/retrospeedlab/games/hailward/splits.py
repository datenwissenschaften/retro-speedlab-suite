from retrospeedlab.games.hailward.layout import SPLIT, SPLIT_SIZE, WAVE, WAVE_SPLITS
from retrospeedlab.games.hailward.stage import in_endless
from retrospeedlab.games.hailward.waves import WAVES
from retrospeedlab.games.shared.ram import set_triple, triple


def save_split(ram: bytearray) -> None:
    if not in_endless(ram) and ram[WAVE] < len(WAVES):
        set_triple(ram, WAVE_SPLITS + ram[WAVE] * SPLIT_SIZE, triple(ram, SPLIT))
