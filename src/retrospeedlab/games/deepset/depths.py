from retrospeedlab.games.deepset.endless import in_endless, run_level
from retrospeedlab.games.deepset.grid import Depth, build_depth
from retrospeedlab.games.deepset.layout import DEPTH
from retrospeedlab.games.deepset.plans import BOSS_DEPTH, PLANS
from retrospeedlab.games.shared.ram import Memory

DEPTHS = tuple(build_depth(plan) for plan in PLANS)


def current_depth(ram: Memory) -> Depth:
    return run_level(ram).depth if in_endless(ram) else DEPTHS[ram[DEPTH]]


def in_nest(ram: Memory) -> bool:
    return ram[DEPTH] == BOSS_DEPTH
