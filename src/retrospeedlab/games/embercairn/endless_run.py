from retrospeedlab.games.embercairn.codes import QUOTA_BANNER
from retrospeedlab.games.embercairn.effects import banner
from retrospeedlab.games.embercairn.layout import (
    BANKED,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    MAX_WARMTH,
    RNG,
    WARMTH,
)
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.embercairn.tuning import COUNT_LIMIT
from retrospeedlab.games.shared.ram import Memory, set_word, word


def quotas_banked(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED)


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, word(ram, RNG))
    set_word(ram, ENDLESS_CLEARED, 0)


def next_quota(ram: bytearray, plan: NightPlan) -> None:
    set_word(ram, BANKED, max(0, word(ram, BANKED) - plan.quota))
    set_word(ram, ENDLESS_CLEARED, min(COUNT_LIMIT, quotas_banked(ram) + 1))
    ram[WARMTH] = min(ram[MAX_WARMTH], ram[WARMTH] + 1)
    banner(ram, QUOTA_BANNER, quotas_banked(ram))


def close_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 0
