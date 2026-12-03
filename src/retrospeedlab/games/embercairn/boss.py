from retrospeedlab.games.embercairn.codes import BOSS_BANNER, BOSS_CALL, BOSS_HIT, CINDER, SMOKE, SMUDGE
from retrospeedlab.games.embercairn.effects import banner, burst, shake, signal, spark
from retrospeedlab.games.embercairn.foes import spawn_foe
from retrospeedlab.games.embercairn.harm import hurt
from retrospeedlab.games.embercairn.layout import (
    BOSS_AIM,
    BOSS_CALLED,
    BOSS_FLASH,
    BOSS_HP,
    BOSS_STATE,
    BOSS_SUMMON,
    BOSS_TIMER,
    BOSS_X,
)
from retrospeedlab.games.embercairn.motion import DIRECTIONS, heading, point_at, put, scaled, shove, sign
from retrospeedlab.games.embercairn.plans import Boss, NightPlan
from retrospeedlab.games.embercairn.ring import Ring, scorched
from retrospeedlab.games.embercairn.tuning import BOSS_FLASH as FLASH_FRAMES
from retrospeedlab.games.embercairn.tuning import FLAME_REACH
from retrospeedlab.games.shared.ram import Memory

RISE, CHASE, WIND, CHARGE = range(4)
RISE_FRAMES = 60
WIND_FRAMES = 30
CHARGE_FRAMES = 26
CHARGE_SPEED = 40
BOSS_HALF = 10
TIDE_HALF = 18
CONTACT_SLACK = 5
SUMMON_SPREAD = 18
HIT_SHAKE = 3
CALL_SHAKE = 20
BOSS_START = (128, 40)


def boss_point(ram: Memory) -> tuple[int, int]:
    return point_at(ram, BOSS_X)


def boss_alive(ram: Memory) -> bool:
    return bool(ram[BOSS_CALLED] and ram[BOSS_HP])


def call_boss(ram: bytearray, plan: NightPlan) -> None:
    if plan.boss is None:
        return
    x, y = BOSS_START if plan.boss.tide else plan.dens[0]
    put(ram, BOSS_X, x, y)
    ram[BOSS_HP], ram[BOSS_STATE], ram[BOSS_TIMER] = plan.boss.health, RISE, RISE_FRAMES
    ram[BOSS_SUMMON], ram[BOSS_FLASH], ram[BOSS_CALLED] = plan.boss.summon_every, 0, 1
    banner(ram, BOSS_BANNER, 0)
    signal(ram, BOSS_CALL)
    shake(ram, CALL_SHAKE)


def summon(ram: bytearray, boss: Boss) -> None:
    if not boss.summon_every:
        return
    ram[BOSS_SUMMON] = max(0, ram[BOSS_SUMMON] - 1)
    if ram[BOSS_SUMMON]:
        return
    ram[BOSS_SUMMON] = boss.summon_every
    x, y = boss_point(ram)
    for index in range(boss.summons):
        dx, dy = DIRECTIONS[index * len(DIRECTIONS) // boss.summons]
        spawn_foe(ram, SMUDGE, x + dx * SUMMON_SPREAD, y + dy * SUMMON_SPREAD)


def chase(ram: bytearray, boss: Boss, hero: tuple[int, int]) -> None:
    x, y = boss_point(ram)
    dx, dy = hero[0] - x, hero[1] - y
    if boss.charge_every and not ram[BOSS_TIMER]:
        ram[BOSS_STATE], ram[BOSS_TIMER] = WIND, WIND_FRAMES
        ram[BOSS_AIM] = heading(dx, dy)
        return
    shove(ram, BOSS_X, *scaled(sign(dx), sign(dy), boss.speed))


def move_boss(ram: bytearray, boss: Boss, hero: tuple[int, int]) -> None:
    ram[BOSS_TIMER] = max(0, ram[BOSS_TIMER] - 1)
    state = ram[BOSS_STATE]
    if state == CHASE:
        chase(ram, boss, hero)
    elif state == CHARGE:
        shove(ram, BOSS_X, *scaled(*DIRECTIONS[ram[BOSS_AIM] % len(DIRECTIONS)], CHARGE_SPEED))
    if ram[BOSS_TIMER]:
        return
    if state in (RISE, CHARGE):
        ram[BOSS_STATE], ram[BOSS_TIMER] = CHASE, boss.charge_every
    elif state == WIND:
        ram[BOSS_STATE], ram[BOSS_TIMER] = CHARGE, CHARGE_FRAMES


def boss_half(boss: Boss) -> int:
    return TIDE_HALF if boss.tide else BOSS_HALF


def scorch_boss(ram: bytearray, ring: Ring | None, half: int) -> int:
    if ram[BOSS_FLASH]:
        ram[BOSS_FLASH] -= 1
        return 0
    x, y = boss_point(ram)
    if ring is None or ram[BOSS_STATE] == RISE or not scorched(ring, x, y, FLAME_REACH + half):
        return 0
    ram[BOSS_HP] = max(0, ram[BOSS_HP] - ring.damage)
    ram[BOSS_FLASH] = FLASH_FRAMES
    burst(ram, x, y, CINDER, half)
    shake(ram, HIT_SHAKE)
    return BOSS_HIT


def update_boss(ram: bytearray, plan: NightPlan, hero: tuple[int, int], ring: Ring | None) -> int:
    if plan.boss is None or not boss_alive(ram):
        return 0
    move_boss(ram, plan.boss, hero)
    if ram[BOSS_STATE] != RISE:
        summon(ram, plan.boss)
    half = boss_half(plan.boss)
    events = scorch_boss(ram, ring, half)
    x, y = boss_point(ram)
    reach = half + CONTACT_SLACK
    if ram[BOSS_STATE] == RISE:
        spark(ram, x + ram[BOSS_TIMER] % half - half // 2, y + half, SMOKE, 0)
    elif abs(x - hero[0]) < reach and abs(y - hero[1]) < reach:
        hurt(ram, x, y)
    return events
