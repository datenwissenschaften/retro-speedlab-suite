from retrospeedlab.games.embercairn.codes import DROWSE, LURCHER, SMUDGE
from retrospeedlab.games.embercairn.foes import living, spawn_foe
from retrospeedlab.games.embercairn.layout import RNG, SPAWN_TIMER
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.shared.lcg import next_random

KINDS = (SMUDGE, LURCHER, DROWSE)
JITTER = 17
FIRST_SPAWN = 30


def pick_kind(ram: bytearray, weights: tuple[int, int, int]) -> int:
    roll = next_random(ram, RNG) % sum(weights)
    for kind, weight in zip(KINDS, weights, strict=True):
        if roll < weight:
            return kind
        roll -= weight
    return SMUDGE


def spawn_wave(ram: bytearray, plan: NightPlan) -> None:
    ram[SPAWN_TIMER] = max(0, ram[SPAWN_TIMER] - 1)
    if ram[SPAWN_TIMER]:
        return
    waves = plan.waves
    ram[SPAWN_TIMER] = waves.every
    alive = living(ram)
    for _ in range(min(waves.batch, waves.cap - alive)):
        x, y = plan.dens[next_random(ram, RNG) % len(plan.dens)]
        x += next_random(ram, RNG) % JITTER - JITTER // 2
        y += next_random(ram, RNG) % JITTER - JITTER // 2
        spawn_foe(ram, pick_kind(ram, waves.weights), x, y)
