from functools import lru_cache

from retrospeedlab.games.embercairn.plans import MENHIR, ROCK, TUFT, NightPlan, Point, Scenery, Waves
from retrospeedlab.games.shared.endless import level_seed, mixed

CAPPED_FROM = 12
HEARTH = (128, 104)
NEAR, FAR_X, FAR_Y = 14, 242, 194
EDGE_NAMES = ("NORTH", "EAST", "SOUTH", "WEST")
HINT = "EVERY QUOTA BANKED TURNS THE WIND"
FIRST_DENS, MOST_DENS = 2, 4
FIRST_QUOTA, QUOTA_STEP = 8, 2
FIRST_EVERY, EVERY_STEP = 80, 4
FIRST_CAP, CAP_STEP = 14, 2
BATCH_EVERY, HASTE_EVERY, LURCHER_EVERY, DROWSE_EVERY = 4, 3, 3, 4
MOST_LURCHERS, MOST_DROWSES, SMUDGE_WEIGHT = 3, 3, 3
SCENERY_SALT = 0x5CE7
SCENERY_KINDS = (ROCK, TUFT, TUFT, MENHIR)
SCENERY_SPOTS = (
    (36, 36),
    (90, 30),
    (170, 34),
    (222, 40),
    (40, 100),
    (216, 100),
    (36, 170),
    (96, 180),
    (164, 176),
    (220, 168),
    (80, 70),
    (176, 70),
    (80, 140),
    (176, 140),
)
SCENERY_COUNT = 8
SHIFT = 8
EVEN_THEMES = 6
CACHED_PLANS = 64


def roll(seed: int, index: int, sides: int) -> int:
    return mixed(seed << SHIFT | index) % sides


def den(seed: int, index: int) -> tuple[int, Point]:
    edge = roll(seed, index * 2, len(EDGE_NAMES))
    along_x = NEAR + roll(seed, index * 2 + 1, FAR_X - NEAR)
    along_y = NEAR + roll(seed, index * 2 + 1, FAR_Y - NEAR)
    spots = ((along_x, NEAR), (FAR_X, along_y), (along_x, FAR_Y), (NEAR, along_y))
    return edge, spots[edge]


def waves(ramp: int) -> Waves:
    weights = (SMUDGE_WEIGHT, min(MOST_LURCHERS, ramp // LURCHER_EVERY), min(MOST_DROWSES, ramp // DROWSE_EVERY))
    return Waves(
        FIRST_EVERY - EVERY_STEP * ramp,
        2 + ramp // BATCH_EVERY,
        weights,
        ramp // HASTE_EVERY,
        FIRST_CAP + CAP_STEP * ramp,
    )


def scenery(seed: int) -> tuple[Scenery, ...]:
    salted = (seed ^ SCENERY_SALT) & 0xFFFF
    order = sorted(range(len(SCENERY_SPOTS)), key=lambda index: roll(salted, index, 0x10000))
    chosen = sorted(order[:SCENERY_COUNT])
    return tuple(
        Scenery(SCENERY_KINDS[roll(salted, index + 0x40, len(SCENERY_KINDS))], *SCENERY_SPOTS[index])
        for index in chosen
    )


@lru_cache(maxsize=CACHED_PLANS)
def endless_plan(seed: int, number: int) -> NightPlan:
    ramp = min(number, CAPPED_FROM)
    wave_seed = level_seed(seed, number)
    count = min(MOST_DENS, FIRST_DENS + ramp // (CAPPED_FROM // 2))
    dens = [den(wave_seed, index) for index in range(count)]
    name = f"{EDGE_NAMES[dens[0][0]]} WIND"
    quota = FIRST_QUOTA + QUOTA_STEP * ramp
    points = tuple(point for _, point in dens)
    return NightPlan(name, HINT, number % EVEN_THEMES, HEARTH, points, quota, waves(ramp), None, scenery(seed))
