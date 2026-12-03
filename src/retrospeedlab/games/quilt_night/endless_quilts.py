from retrospeedlab.games.quilt_night.codes import BOBBIN, LEFT, LEFT_HAND, MOTH, PATTERNS, RIGHT, RIGHT_HAND, SNARL
from retrospeedlab.games.quilt_night.quilt import Flier, Pane, Quilt, Snip
from retrospeedlab.games.quilt_night.tuning import COLUMNS
from retrospeedlab.games.shared.endless import level_seed

CAPPED_FROM = 12
FIRST_GOAL = 60
GOAL_STEP = 1
SPOOL = 40
MOTH_SPEED = 10
SPEED_STEP = 4
FLIER_ROWS = (40, 56, 72)
FLIER_SPAN = 160
FLIER_LEFT = 40
PIN_SPOTS = ((15, 36), (45, 36), (30, 24), (15, 12), (45, 12), (30, 36))
PANE_SPOTS = (Pane(8, 24, 6, 6), Pane(46, 24, 6, 6), Pane(27, 4, 6, 6))
NAMES = ("PATCHWORK", "CRAZY QUILT", "SCRAP BAG", "ODD SOCKS", "LAST LIGHT", "NIGHT SHIFT", "DARNING HOUR")
TAGLINES = ("STITCH TILL DAWN", "MORE MOTHS, LESS THREAD", "THE NIGHT GOES ON")


def tier(number: int) -> int:
    return min(number, CAPPED_FROM)


def roll(seed: int, number: int, salt: int) -> int:
    return level_seed(seed ^ salt, number)


def fliers(seed: int, number: int) -> tuple[Flier, ...]:
    level = tier(number)
    kinds = [MOTH] * (1 + level // 4)
    if level >= 3 and roll(seed, number, 1) % 2:
        kinds.append(BOBBIN)
    if level >= 6 and roll(seed, number, 2) % 3 == 0:
        kinds.append(SNARL)
    picked: list[Flier] = []
    for index, kind in enumerate(kinds):
        bits = roll(seed, number, 16 + index)
        x = FLIER_LEFT + bits % FLIER_SPAN
        heading = 2 + 4 * (bits >> 8 & 3) if kind == BOBBIN else bits >> 4 & 15
        speed = MOTH_SPEED + level // SPEED_STEP + (12 if kind == BOBBIN else 0)
        picked.append(Flier(kind, x, FLIER_ROWS[index % len(FLIER_ROWS)], heading, speed))
    return tuple(picked)


def snips(seed: int, number: int) -> tuple[Snip, ...]:
    count = min(3, tier(number) // 3)
    placed: list[Snip] = []
    for index in range(count):
        column = roll(seed, number, 32 + index) % (COLUMNS + 1)
        hand = LEFT_HAND if index % 2 == 0 else RIGHT_HAND
        placed.append(Snip(column, 0, hand, RIGHT if hand == LEFT_HAND else LEFT))
    return tuple(placed)


def pins(seed: int, number: int) -> tuple[tuple[int, int], ...]:
    if tier(number) < 2 or roll(seed, number, 3) % 3:
        return ()
    return PIN_SPOTS[: 2 + tier(number) // 3]


def panes(seed: int, number: int) -> tuple[Pane, ...]:
    if tier(number) < 4 or roll(seed, number, 4) % 2:
        return ()
    return PANE_SPOTS[: 1 + roll(seed, number, 5) % len(PANE_SPOTS)]


def endless_quilt(seed: int, number: int) -> Quilt:
    level = tier(number)
    pattern = roll(seed, number, 0) % PATTERNS
    return Quilt(
        NAMES[(pattern + number) % len(NAMES)],
        TAGLINES[min(len(TAGLINES) - 1, level // 5)],
        pattern,
        FIRST_GOAL + level * GOAL_STEP,
        SPOOL,
        fliers(seed, number),
        snips(seed, number),
        1 + level // 10,
        pins(seed, number),
        panes(seed, number),
    )
