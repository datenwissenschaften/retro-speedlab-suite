from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.tiltknight.board import CENTER_RAMP, LEFT_RAMP, RAMPS, RIGHT_RAMP, Ramp, Table
from retrospeedlab.games.tiltknight.geometry import Point, Shape
from retrospeedlab.games.tiltknight.tables import bumper, post, target
from retrospeedlab.games.tiltknight.tuning import TOP_TIER

Spot = tuple[Point, Point, frozenset[Ramp]]

BUMPER_MODULES: tuple[tuple[tuple[Point, ...], frozenset[Ramp]], ...] = (
    (((100, 60), (144, 60), (122, 84)), frozenset({CENTER_RAMP})),
    (((96, 64), (148, 64)), frozenset()),
    (((92, 52), (122, 68), (152, 84)), frozenset({CENTER_RAMP, RIGHT_RAMP})),
    (((104, 56), (140, 56), (104, 90), (140, 90)), frozenset({CENTER_RAMP})),
    (((122, 52), (98, 80), (146, 80)), frozenset({CENTER_RAMP})),
    (((152, 52), (122, 68), (92, 84)), frozenset({LEFT_RAMP, CENTER_RAMP})),
    (((92, 60), (152, 60)), frozenset()),
)
POST_MODULES: tuple[tuple[Point, ...], ...] = (
    (),
    ((88, 108), (156, 108)),
    ((122, 104),),
)
TARGET_SPOTS: tuple[Spot, ...] = (
    ((84, 34), (96, 30), frozenset()),
    ((116, 30), (128, 30), frozenset({CENTER_RAMP})),
    ((150, 30), (162, 30), frozenset()),
    ((60, 70), (66, 60), frozenset({LEFT_RAMP})),
    ((178, 60), (184, 70), frozenset({RIGHT_RAMP})),
    ((64, 110), (70, 100), frozenset({LEFT_RAMP})),
    ((174, 100), (180, 110), frozenset({RIGHT_RAMP})),
    ((66, 128), (72, 118), frozenset()),
    ((172, 118), (178, 128), frozenset()),
    ((118, 124), (126, 124), frozenset()),
    ((96, 124), (104, 116), frozenset()),
    ((140, 116), (148, 124), frozenset()),
)
FIRST_TARGETS = 3
MOST_TARGETS = 6
FLOORS_PER_TARGET = 3
FLOORS_PER_TIER = 3
CAPPED_FROM = max((MOST_TARGETS - FIRST_TARGETS) * FLOORS_PER_TARGET, TOP_TIER * FLOORS_PER_TIER)
SHIFT = 8


def target_count(number: int) -> int:
    return min(MOST_TARGETS, FIRST_TARGETS + number // FLOORS_PER_TARGET)


def endless_tier(number: int) -> int:
    return min(TOP_TIER, number // FLOORS_PER_TIER)


def picks(seed: int, number: int, count: int) -> list[int]:
    state = level_seed(seed, number)
    rolls: list[int] = []
    for index in range(count):
        state = level_seed(state, index)
        rolls.append(state)
    return rolls


def chosen_spots(rolls: list[int], ramp: Ramp, count: int) -> list[Spot]:
    open_spots = [spot for spot in TARGET_SPOTS if ramp not in spot[2]]
    ordered = sorted(open_spots, key=lambda spot: rolls[TARGET_SPOTS.index(spot)])
    return ordered[:count]


def endless_table(seed: int, number: int) -> Table:
    rolls = picks(seed, number, len(TARGET_SPOTS) + 3)
    ramp = RAMPS[rolls[-1] % len(RAMPS)]
    fitting = [points for points, blocked in BUMPER_MODULES if ramp not in blocked]
    bumpers = fitting[rolls[-2] % len(fitting)]
    posts = POST_MODULES[(rolls[-3] >> SHIFT) % len(POST_MODULES)]
    spots = chosen_spots(rolls, ramp, target_count(number))
    shapes: tuple[Shape, ...] = (
        *(bumper(spot, index) for index, spot in enumerate(bumpers)),
        *(post(spot) for spot in posts),
        *(target(start, end, index) for index, (start, end, _) in enumerate(spots)),
    )
    return Table(f"FLOOR {number + 1}", shapes, ramp, endless_tier(number))
