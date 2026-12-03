from retrospeedlab.games.drumfort.boss import boss_brain, boss_land
from retrospeedlab.games.drumfort.cast import FOES
from retrospeedlab.games.drumfort.codes import (
    BREACH_BANNER,
    BREACHED,
    BROKEN,
    CHEW,
    CHOMPED,
    DUST,
    FERROX,
    HOP,
    LOCK_POP,
    PUFF,
    REAR,
    SKIPPER,
    WALK,
)
from retrospeedlab.games.drumfort.drum import post, turning
from retrospeedlab.games.drumfort.effects import banner, flash, popup, shake, signal, spark
from retrospeedlab.games.drumfort.grid import LANES, column_at, column_center, lane_foot, on_grid
from retrospeedlab.games.drumfort.layout import (
    DEFENDER_FLASH,
    DEFENDER_HP,
    DEFENDER_KIND,
    FOE_AUX,
    FOE_FLASH,
    FOE_HP,
    FOE_KIND,
    FOE_LANE,
    FOE_SIZE,
    FOE_STATE,
    FOE_TIMER,
    FOE_X,
    GARRISON_SIZE,
    LOCKS,
    RNG,
)
from retrospeedlab.games.drumfort.roster import foe_front, live_foes, start_hop
from retrospeedlab.games.drumfort.tuning import (
    FLASH_FRAMES,
    GATE_X,
    HOP_EVERY,
    HOP_FRAMES,
    SHAKE_BREACH,
    SUB,
)
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word, word

BITE_FLASH = 6
BREACH_RISE = 14


def blocker(ram: bytearray, base: int) -> int | None:
    if ram[base + FOE_STATE] not in (WALK, CHEW):
        return None
    column = column_at(foe_front(ram, base))
    if not on_grid(column):
        return None
    defender = post(ram, ram[base + FOE_LANE], column)
    return defender if ram[defender + DEFENDER_KIND] else None


def bite(ram: bytearray, base: int, defender: int) -> None:
    if ram[base + FOE_TIMER]:
        ram[base + FOE_TIMER] -= 1
        return
    foe = FOES[ram[base + FOE_KIND]]
    ram[base + FOE_TIMER] = foe.chew_every
    left = max(0, word(ram, defender + DEFENDER_HP) - foe.bite)
    set_word(ram, defender + DEFENDER_HP, left)
    ram[defender + DEFENDER_FLASH] = BITE_FLASH
    signal(ram, CHOMPED)
    if left:
        return
    ram[defender : defender + GARRISON_SIZE] = bytes(GARRISON_SIZE)
    column = column_at(foe_front(ram, base))
    spark(ram, column_center(column), lane_foot(ram[base + FOE_LANE]) - 8, PUFF)
    signal(ram, BROKEN)


def walk(ram: bytearray, base: int) -> None:
    speed = FOES[ram[base + FOE_KIND]].speed
    set_word(ram, base + FOE_X, max(0, word(ram, base + FOE_X) - speed))


def skip_lane(ram: bytearray, base: int) -> None:
    ram[base + FOE_AUX] = max(0, ram[base + FOE_AUX] - 1)
    if ram[base + FOE_AUX] or ram[base + FOE_STATE] not in (WALK, CHEW):
        return
    lane = ram[base + FOE_LANE]
    step = 1 if lane == 0 else -1 if lane == LANES - 1 else (1 if next_random(ram, RNG) & 1 else -1)
    ram[base + FOE_AUX] = HOP_EVERY
    start_hop(ram, base, lane + step, HOP_FRAMES)


def finish_hop(ram: bytearray, base: int) -> None:
    ram[base + FOE_STATE] = WALK
    x = word(ram, base + FOE_X) // SUB
    spark(ram, x, lane_foot(ram[base + FOE_LANE]), DUST)
    if ram[base + FOE_KIND] == FERROX:
        boss_land(ram, base)


def breach(ram: bytearray, base: int) -> None:
    ram[LOCKS] = 0 if ram[base + FOE_KIND] == FERROX else max(0, ram[LOCKS] - 1)
    popup(ram, GATE_X, lane_foot(ram[base + FOE_LANE]) - BREACH_RISE, ram[LOCKS], LOCK_POP)
    ram[base : base + FOE_SIZE] = bytes(FOE_SIZE)
    shake(ram, SHAKE_BREACH)
    flash(ram, FLASH_FRAMES)
    banner(ram, BREACH_BANNER, ram[LOCKS])
    signal(ram, BREACHED)


def hop(ram: bytearray, base: int) -> None:
    ram[base + FOE_TIMER] = max(0, ram[base + FOE_TIMER] - 1)
    walk(ram, base)
    if not ram[base + FOE_TIMER]:
        finish_hop(ram, base)


def advance_foe(ram: bytearray, base: int) -> None:
    kind = ram[base + FOE_KIND]
    if kind == FERROX:
        boss_brain(ram, base)
    elif kind == SKIPPER:
        skip_lane(ram, base)
    state = ram[base + FOE_STATE]
    if state == HOP:
        hop(ram, base)
        return
    if state == REAR or (state == CHEW and turning(ram)):
        return
    defender = blocker(ram, base)
    ram[base + FOE_STATE] = WALK if defender is None else CHEW
    if defender is None:
        walk(ram, base)
        return
    bite(ram, base, defender)


def update_foes(ram: bytearray) -> None:
    for base in list(live_foes(ram)):
        ram[base + FOE_FLASH] = max(0, ram[base + FOE_FLASH] - 1)
        advance_foe(ram, base)
        if ram[base + FOE_KIND] and word(ram, base + FOE_HP) and foe_front(ram, base) < GATE_X:
            breach(ram, base)
