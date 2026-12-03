from retrospeedlab.games.embercairn.boss import boss_alive, call_boss, update_boss
from retrospeedlab.games.embercairn.codes import CLEAR, DEFEAT, LEVEL, MUSIC, PICK, PLAY
from retrospeedlab.games.embercairn.effects import signal
from retrospeedlab.games.embercairn.embers import bank, gather
from retrospeedlab.games.embercairn.endless_run import next_quota
from retrospeedlab.games.embercairn.foes import clear_foes, update_foes
from retrospeedlab.games.embercairn.harm import hero_point
from retrospeedlab.games.embercairn.hero import update_hero
from retrospeedlab.games.embercairn.layout import (
    BANKED,
    BOSS_CALLED,
    FRAME,
    MODE,
    MODE_TIMER,
    NIGHT,
    NIGHT_SPLITS,
    PENDING,
    SPLIT,
    SPLIT_SIZE,
)
from retrospeedlab.games.embercairn.nights import LAST_NIGHT
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.embercairn.ring import burn_ring, ring_of
from retrospeedlab.games.embercairn.stage import in_endless, night_plan
from retrospeedlab.games.embercairn.tuning import CLEAR_FRAMES, DEFEAT_FRAMES, EMBER_TICK
from retrospeedlab.games.embercairn.upgrades import grant_ranks, roll_options
from retrospeedlab.games.embercairn.waves import spawn_wave
from retrospeedlab.games.shared.ram import set_triple, triple, word


def record_split(ram: bytearray) -> None:
    set_triple(ram, NIGHT_SPLITS + ram[NIGHT] * SPLIT_SIZE, triple(ram, SPLIT))


def end_night(ram: bytearray) -> None:
    record_split(ram)
    clear_foes(ram)
    final = ram[NIGHT] == LAST_NIGHT
    ram[MODE], ram[MODE_TIMER] = (DEFEAT, DEFEAT_FRAMES) if final else (CLEAR, CLEAR_FRAMES)
    signal(ram, MUSIC)


def settle_quota(ram: bytearray, plan: NightPlan) -> None:
    if in_endless(ram):
        while word(ram, BANKED) >= plan.quota:
            next_quota(ram, plan)
            plan = night_plan(ram)
    elif not ram[BOSS_CALLED] and word(ram, BANKED) >= plan.quota:
        call_boss(ram, plan)
    grant_ranks(ram)


def level_up(ram: bytearray) -> None:
    if ram[PENDING]:
        roll_options(ram)
        ram[MODE] = PICK
        signal(ram, LEVEL)


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    plan = night_plan(ram)
    signal(ram, update_hero(ram, held, pressed))
    signal(ram, burn_ring(ram))
    ring, hero = ring_of(ram), hero_point(ram)
    spawn_wave(ram, plan)
    signal(ram, update_foes(ram, hero, ring, plan.waves.haste))
    if boss_alive(ram):
        signal(ram, update_boss(ram, plan, hero, ring))
        if not boss_alive(ram):
            end_night(ram)
            return
    if ram[MODE] != PLAY:
        return
    signal(ram, gather(ram, hero, ram[FRAME] % EMBER_TICK == 0))
    banked = bank(ram, plan, hero)
    if banked:
        signal(ram, banked)
        settle_quota(ram, plan)
        level_up(ram)
