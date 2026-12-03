from retrospeedlab.games.embercairn.boss import call_boss
from retrospeedlab.games.embercairn.codes import NIGHT_BANNER, PLAY, UPGRADE_KINDS
from retrospeedlab.games.embercairn.effects import banner, clear_effects
from retrospeedlab.games.embercairn.embers import clear_embers
from retrospeedlab.games.embercairn.foes import clear_foes
from retrospeedlab.games.embercairn.layout import (
    BANKED,
    BOSS_X,
    BUFFER_TIMER,
    CAIRN_X,
    CARRIED,
    COLD,
    COLD_SLOTS,
    ENTRY_MAX_WARMTH,
    ENTRY_RANK,
    ENTRY_TOTAL,
    ENTRY_UPGRADES,
    HERO_X,
    MAX_WARMTH,
    MODE,
    MODE_TIMER,
    PENDING,
    RANK,
    SPAWN_TIMER,
    SPLIT,
    TOTAL,
    UPGRADES,
    WARMTH,
)
from retrospeedlab.games.embercairn.motion import put
from retrospeedlab.games.embercairn.stage import night_plan
from retrospeedlab.games.embercairn.waves import FIRST_SPAWN
from retrospeedlab.games.shared.ram import set_triple, set_word, word

HERO_BYTES = BUFFER_TIMER + 1 - HERO_X
BOSS_BYTES = 12
CAIRN_BYTES = COLD + COLD_SLOTS * 2 - CAIRN_X


def save_entry(ram: bytearray) -> None:
    ram[ENTRY_UPGRADES : ENTRY_UPGRADES + UPGRADE_KINDS] = ram[UPGRADES : UPGRADES + UPGRADE_KINDS]
    ram[ENTRY_RANK], ram[ENTRY_MAX_WARMTH] = ram[RANK], ram[MAX_WARMTH]
    set_word(ram, ENTRY_TOTAL, word(ram, TOTAL))


def restore_entry(ram: bytearray) -> None:
    ram[UPGRADES : UPGRADES + UPGRADE_KINDS] = ram[ENTRY_UPGRADES : ENTRY_UPGRADES + UPGRADE_KINDS]
    ram[RANK], ram[MAX_WARMTH] = ram[ENTRY_RANK], ram[ENTRY_MAX_WARMTH]
    set_word(ram, TOTAL, word(ram, ENTRY_TOTAL))


def begin_night(ram: bytearray) -> None:
    plan = night_plan(ram)
    restore_entry(ram)
    ram[HERO_X : HERO_X + HERO_BYTES] = bytes(HERO_BYTES)
    ram[CAIRN_X : CAIRN_X + CAIRN_BYTES] = bytes(CAIRN_BYTES)
    ram[BOSS_X : BOSS_X + BOSS_BYTES] = bytes(BOSS_BYTES)
    ram[WARMTH], ram[CARRIED], ram[PENDING] = ram[MAX_WARMTH], 0, 0
    set_word(ram, BANKED, 0)
    set_triple(ram, SPLIT, 0)
    clear_foes(ram)
    clear_embers(ram)
    clear_effects(ram)
    put(ram, HERO_X, *plan.hearth)
    ram[SPAWN_TIMER] = FIRST_SPAWN
    ram[MODE], ram[MODE_TIMER] = PLAY, 0
    banner(ram, NIGHT_BANNER, 0)
    if not plan.quota:
        call_boss(ram, plan)
