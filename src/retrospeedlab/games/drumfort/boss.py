from retrospeedlab.games.drumfort.cast import DEFENDERS, FOES
from retrospeedlab.games.drumfort.codes import FERROX, HOP, NIBBLER, RAGE_BANNER, REAR, RING, STOMPED, WARNED
from retrospeedlab.games.drumfort.drum import post
from retrospeedlab.games.drumfort.effects import banner, shake, signal, spark
from retrospeedlab.games.drumfort.grid import COLUMNS, LANES, lane_foot
from retrospeedlab.games.drumfort.layout import (
    DEFENDER_KIND,
    FOE_AUX,
    FOE_FROM,
    FOE_LANE,
    FOE_PHASE,
    FOE_STATE,
    FOE_TIMER,
)
from retrospeedlab.games.drumfort.roster import foe_hp, foe_x, spawn_foe, start_hop, table_full
from retrospeedlab.games.drumfort.tuning import (
    BOSS_HOP_EVERY,
    BOSS_HOP_FRAMES,
    BOSS_PHASES,
    BOSS_SUMMONS,
    REAR_FRAMES,
    SHAKE_STOMP,
)
from retrospeedlab.games.shared.ram import Memory

SUMMON_OFFSET = 18
SUMMON_LANES = (-1, 1)
SUMMON_STEP = 14


def lane_firepower(ram: Memory, lane: int) -> int:
    kinds = (ram[post(ram, lane, column) + DEFENDER_KIND] for column in range(COLUMNS))
    return sum(DEFENDERS[kind].firepower for kind in kinds if kind)


def weakest_lane(ram: Memory, lane: int) -> int:
    return min(range(LANES), key=lambda each: (lane_firepower(ram, each), abs(each - lane), each))


def phase_due(ram: Memory, base: int) -> bool:
    phase = ram[base + FOE_PHASE]
    threshold = FOES[FERROX].hp * (BOSS_PHASES - 1 - phase) // BOSS_PHASES
    return phase < BOSS_PHASES - 1 and foe_hp(ram, base) <= threshold


def summon(ram: bytearray, base: int) -> None:
    ram[base + FOE_PHASE] += 1
    lane, x = ram[base + FOE_LANE], foe_x(ram, base) + SUMMON_OFFSET
    lanes = [lane + offset for offset in SUMMON_LANES if 0 <= lane + offset < LANES]
    for index in range(BOSS_SUMMONS * len(lanes)):
        if table_full(ram):
            break
        spawn_foe(ram, NIBBLER, lanes[index % len(lanes)], x + index // len(lanes) * SUMMON_STEP)
    banner(ram, RAGE_BANNER, ram[base + FOE_PHASE])
    signal(ram, WARNED)


def rear(ram: bytearray, base: int) -> None:
    ram[base + FOE_TIMER] = max(0, ram[base + FOE_TIMER] - 1)
    if not ram[base + FOE_TIMER]:
        start_hop(ram, base, ram[base + FOE_FROM], BOSS_HOP_FRAMES)


def plan_hop(ram: bytearray, base: int) -> None:
    ram[base + FOE_AUX] = max(0, ram[base + FOE_AUX] - 1)
    if ram[base + FOE_AUX]:
        return
    ram[base + FOE_AUX] = BOSS_HOP_EVERY
    target = weakest_lane(ram, ram[base + FOE_LANE])
    if target == ram[base + FOE_LANE]:
        return
    ram[base + FOE_STATE], ram[base + FOE_TIMER], ram[base + FOE_FROM] = REAR, REAR_FRAMES, target
    signal(ram, WARNED)


def boss_brain(ram: bytearray, base: int) -> None:
    if phase_due(ram, base):
        summon(ram, base)
    state = ram[base + FOE_STATE]
    if state == REAR:
        rear(ram, base)
    elif state != HOP:
        plan_hop(ram, base)


def boss_land(ram: bytearray, base: int) -> None:
    spark(ram, foe_x(ram, base), lane_foot(ram[base + FOE_LANE]) - 4, RING)
    shake(ram, SHAKE_STOMP)
    signal(ram, STOMPED)
