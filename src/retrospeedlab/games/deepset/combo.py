from retrospeedlab.games.deepset.codes import CHIME, POP_COMBO, POP_HEAL
from retrospeedlab.games.deepset.effects import popup, signal
from retrospeedlab.games.deepset.layout import BANNER, BANNER_VALUE, BEST_COMBO, COMBO, HP, KILLS
from retrospeedlab.games.deepset.tuning import BANNER_FRAMES, COMBO_BANNER, COMBO_HEAL, COUNT_LIMIT, MAX_HP
from retrospeedlab.games.shared.ram import set_word, word

BYTE_LIMIT = 0xFF
HEAL_RISE = 14


def score_kill(ram: bytearray, center: tuple[int, int]) -> None:
    ram[COMBO] = min(BYTE_LIMIT, ram[COMBO] + 1)
    ram[BEST_COMBO] = max(ram[BEST_COMBO], ram[COMBO])
    set_word(ram, KILLS, min(COUNT_LIMIT, word(ram, KILLS) + 1))
    if ram[COMBO] > 1:
        popup(ram, center, POP_COMBO, ram[COMBO])


def end_combo(ram: bytearray, center: tuple[int, int]) -> None:
    combo, ram[COMBO] = ram[COMBO], 0
    if combo < COMBO_BANNER:
        return
    ram[BANNER], ram[BANNER_VALUE] = BANNER_FRAMES, combo
    signal(ram, CHIME)
    if combo >= COMBO_HEAL and ram[HP] < MAX_HP:
        ram[HP] += 1
        popup(ram, (center[0], center[1] - HEAL_RISE), POP_HEAL, 1)
