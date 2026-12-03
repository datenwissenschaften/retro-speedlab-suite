from retrospeedlab.games.shared.pad import SELECT

ENDLESS_BUTTON = SELECT
UNLOCKED_HINT = "SHIFT: ENDLESS MODE"
LOCKED_HINT = "WIN ONCE TO UNLOCK ENDLESS"
WORD = 0xFFFF
SPREAD = 0x45D9F3B
LANE = 0xFFFFFFFF
HALF = 16


def mixed(value: int) -> int:
    value = (value ^ value >> HALF) * SPREAD & LANE
    value = (value ^ value >> HALF) * SPREAD & LANE
    return value ^ value >> HALF


def level_seed(seed: int, number: int) -> int:
    return mixed((seed & WORD) << HALF | number & WORD) & WORD
