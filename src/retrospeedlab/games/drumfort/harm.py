from retrospeedlab.games.drumfort.cast import FOES
from retrospeedlab.games.drumfort.codes import (
    BIG_BOOM,
    BOOM,
    COG_POP,
    CRACKED,
    FERROX,
    POPPED,
    SHARD,
    SPIN_POP,
    SPUN,
    STRUCK,
    TINK,
)
from retrospeedlab.games.drumfort.drum import spinning
from retrospeedlab.games.drumfort.effects import add_cogs, add_score, clamp_byte, flyer, popup, shake, signal, spark
from retrospeedlab.games.drumfort.grid import lane_foot
from retrospeedlab.games.drumfort.layout import (
    BOSS_DOWN,
    BOSS_LANE,
    BOSS_X,
    FOE_FLASH,
    FOE_HP,
    FOE_KIND,
    FOE_LANE,
    FOE_SHIELD,
    FOE_SIZE,
    KILLS,
    PROGRESS,
    SPINS,
)
from retrospeedlab.games.drumfort.roster import foe_hp, foe_x, live_foes
from retrospeedlab.games.drumfort.tuning import POINTS_PER_COG, SHAKE_BOSS, SPIN_MULTIPLIER
from retrospeedlab.games.shared.ram import set_word, word

HIT_FLASH = 6
BODY_RISE = 9
WORD_TOP = 0xFFFF


def bump(ram: bytearray, address: int, amount: int) -> None:
    set_word(ram, address, min(WORD_TOP, word(ram, address) + amount))


def foe_body(ram: bytearray, base: int) -> tuple[int, int]:
    return foe_x(ram, base), lane_foot(ram[base + FOE_LANE]) - BODY_RISE


def chip_shield(ram: bytearray, base: int) -> None:
    ram[base + FOE_SHIELD] -= 1
    x, y = foe_body(ram, base)
    if ram[base + FOE_SHIELD]:
        spark(ram, x - 8, y, TINK)
        signal(ram, STRUCK)
        return
    spark(ram, x - 6, y, SHARD)
    signal(ram, CRACKED)


def damage(ram: bytearray, base: int, amount: int, piercing: bool) -> None:
    if not piercing and ram[base + FOE_SHIELD]:
        chip_shield(ram, base)
        return
    dealt = min(amount, foe_hp(ram, base))
    set_word(ram, base + FOE_HP, foe_hp(ram, base) - dealt)
    bump(ram, PROGRESS, dealt)
    ram[base + FOE_FLASH] = HIT_FLASH
    if foe_hp(ram, base):
        signal(ram, STRUCK)
        return
    defeat(ram, base)


def volley(ram: bytearray, targets: list[int], amount: int) -> None:
    for target in targets:
        # Ferrox falling earlier in the volley routs the foes after it
        if ram[target + FOE_KIND]:
            damage(ram, target, amount, True)


def reward(ram: bytearray, base: int) -> None:
    spun = spinning(ram)
    cogs = FOES[ram[base + FOE_KIND]].scrap * (SPIN_MULTIPLIER if spun else 1)
    x, y = foe_body(ram, base)
    add_cogs(ram, cogs)
    add_score(ram, cogs * POINTS_PER_COG)
    popup(ram, x, y - 6, cogs, SPIN_POP if spun else COG_POP)
    flyer(ram, x, y)
    if spun:
        bump(ram, SPINS, 1)
        signal(ram, SPUN)


def defeat(ram: bytearray, base: int) -> None:
    x, y = foe_body(ram, base)
    bump(ram, KILLS, 1)
    signal(ram, POPPED)
    if ram[base + FOE_KIND] == FERROX:
        ram[BOSS_DOWN], ram[BOSS_X], ram[BOSS_LANE] = 1, clamp_byte(x), ram[base + FOE_LANE]
        shake(ram, SHAKE_BOSS)
        rout(ram)
        return
    spark(ram, x, y, BOOM)
    reward(ram, base)
    ram[base : base + FOE_SIZE] = bytes(FOE_SIZE)


def rout(ram: bytearray) -> None:
    for base in list(live_foes(ram)):
        x, y = foe_body(ram, base)
        spark(ram, x, y, BIG_BOOM if ram[base + FOE_KIND] == FERROX else BOOM)
        ram[base : base + FOE_SIZE] = bytes(FOE_SIZE)
