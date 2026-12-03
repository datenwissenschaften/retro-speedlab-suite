from retrospeedlab.games.counterfall.layout import AREA, AREA_SPLITS, SPLIT, SPLIT_SIZE


def record_split(ram: bytearray) -> None:
    split = AREA_SPLITS + ram[AREA] * SPLIT_SIZE
    ram[split : split + SPLIT_SIZE] = ram[SPLIT : SPLIT + SPLIT_SIZE]
