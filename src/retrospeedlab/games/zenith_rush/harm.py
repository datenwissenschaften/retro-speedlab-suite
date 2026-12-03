from retrospeedlab.games.zenith_rush.boss import boss_box, hurt_boss, phase_of
from retrospeedlab.games.zenith_rush.bullets import BULLET_BASES, LANE_BASES, bullet_x, bullet_y, striking
from retrospeedlab.games.zenith_rush.codes import (
    BOOM,
    FENCE,
    NEEDLE,
    ORB,
    PELLET,
    PUFF,
    REFLECTED,
    STORM,
    TINK,
    TINK_MARK,
)
from retrospeedlab.games.zenith_rush.effects import chain, shake, signal, spark
from retrospeedlab.games.zenith_rush.foe_moves import storm_striking
from retrospeedlab.games.zenith_rush.foes import FOE_BASES, KINDS, foe_x, foe_y, remove_foe
from retrospeedlab.games.zenith_rush.kills import crack_foe, damage_foe
from retrospeedlab.games.zenith_rush.layout import (
    BULLET_KIND,
    FOE_KIND,
    LANE_TIMER,
    LANE_X,
    SAFETY,
    SHIP_X,
    SHIP_Y,
    SHOT_LIVE,
    SHOT_SIZE,
    SHOT_SLOTS,
    SHOT_X,
    SHOT_Y,
    SHOTS,
)
from retrospeedlab.games.zenith_rush.tuning import (
    FENCE_HALF_GAP,
    FENCE_HALF_HEIGHT,
    LANE_HALF_WIDTH,
    REFLECT_BOSS_DAMAGE,
    REFLECT_DAMAGE,
    SHAKE_PARRY,
    SHIP_HIT,
    SHOT_SPEED,
)

Box = tuple[int, int, int, int]
SHOT_BASES = range(SHOTS, SHOTS + SHOT_SLOTS * SHOT_SIZE, SHOT_SIZE)
SHOT_TOP = SHOT_SPEED + 2
SHOT_WIDTH, SHOT_LENGTH = 2, 4
BODY_MERCY = 3
BULLET_REACH = {PELLET: (2, 2), ORB: (3, 3), NEEDLE: (1, 4)}
REFLECT_REACH = 4
FENCE_SCORE = 300


def in_gap(ram: bytes | bytearray, base: int, x: int) -> bool:
    return abs(x - foe_x(ram, base)) < FENCE_HALF_GAP


def fence_blocks(ram: bytes | bytearray, base: int, x: int, y: int, reach: int) -> bool:
    return abs(foe_y(ram, base) - y) <= FENCE_HALF_HEIGHT + reach and not in_gap(ram, base, x)


def overlaps(ram: bytes | bytearray, base: int, x: int, y: int, reach: int) -> bool:
    kind = KINDS[ram[base + FOE_KIND]]
    return (
        abs(foe_x(ram, base) - x) <= kind.half_width + reach and abs(foe_y(ram, base) - y) <= kind.half_height + reach
    )


def strike_boss(ram: bytearray) -> None:
    if phase_of(ram).armored:
        signal(ram, TINK)
        return
    hurt_boss(ram, 1)


def shot_lands(ram: bytearray, x: int, y: int, box: Box | None) -> bool:
    for base in FOE_BASES:
        kind = ram[base + FOE_KIND]
        if kind == FENCE and fence_blocks(ram, base, x, y, SHOT_LENGTH):
            spark(ram, x, foe_y(ram, base), PUFF)
            return True
        if kind and KINDS[kind].target and overlaps(ram, base, x, y, SHOT_LENGTH):
            damage_foe(ram, base, 1, False)
            return True
    if box is not None and abs(box[0] - x) <= box[2] and abs(box[1] - y) <= box[3]:
        spark(ram, x, y - SHOT_LENGTH, TINK_MARK if phase_of(ram).armored else PUFF)
        strike_boss(ram)
        return True
    return False


def update_shots(ram: bytearray) -> None:
    box = boss_box(ram)
    for base in SHOT_BASES:
        if not ram[base + SHOT_LIVE]:
            continue
        if ram[base + SHOT_Y] < SHOT_TOP:
            ram[base + SHOT_LIVE] = 0
            continue
        ram[base + SHOT_Y] -= SHOT_SPEED
        if shot_lands(ram, ram[base + SHOT_X], ram[base + SHOT_Y], box):
            ram[base + SHOT_LIVE] = 0


def reflection_lands(ram: bytearray, x: int, y: int, box: Box | None) -> bool:
    for base in FOE_BASES:
        kind = ram[base + FOE_KIND]
        if kind == FENCE and fence_blocks(ram, base, x, y, REFLECT_REACH):
            spark(ram, x, foe_y(ram, base), BOOM)
            remove_foe(ram, base)
            chain(ram, x, y, FENCE_SCORE, 1)
            return True
        if kind and KINDS[kind].target and overlaps(ram, base, x, y, REFLECT_REACH):
            spark(ram, x, y, BOOM)
            crack_foe(ram, base, REFLECT_DAMAGE)
            return True
    if box is not None and abs(box[0] - x) <= box[2] and abs(box[1] - y) <= box[3]:
        spark(ram, x, y, BOOM)
        shake(ram, SHAKE_PARRY)
        hurt_boss(ram, REFLECT_BOSS_DAMAGE)
        return True
    return False


def update_reflections(ram: bytearray) -> None:
    box = boss_box(ram)
    for base in BULLET_BASES:
        if ram[base + BULLET_KIND] == REFLECTED and reflection_lands(
            ram, bullet_x(ram, base), bullet_y(ram, base), box
        ):
            ram[base + BULLET_KIND] = 0


def bullet_hits(ram: bytes | bytearray, x: int, y: int) -> bool:
    for base in BULLET_BASES:
        kind = ram[base + BULLET_KIND]
        if not kind or kind == REFLECTED:
            continue
        reach_x, reach_y = BULLET_REACH[kind]
        if (
            abs(bullet_x(ram, base) - x) <= SHIP_HIT + reach_x - 2
            and abs(bullet_y(ram, base) - y) <= SHIP_HIT + reach_y - 2
        ):
            return True
    return False


def foe_hits(ram: bytes | bytearray, x: int, y: int) -> bool:
    for base in FOE_BASES:
        kind = ram[base + FOE_KIND]
        if not kind:
            continue
        if kind == FENCE and fence_blocks(ram, base, x, y, 1):
            return True
        if (
            kind == STORM
            and storm_striking(ram, base)
            and abs(foe_x(ram, base) - x) < LANE_HALF_WIDTH < y - foe_y(ram, base)
        ):
            return True
        if KINDS[kind].hostile and overlaps(ram, base, x, y, -BODY_MERCY):
            return True
    return False


def lane_hits(ram: bytes | bytearray, x: int) -> bool:
    return any(
        striking(ram[base + LANE_TIMER]) and abs(ram[base + LANE_X] - x) < LANE_HALF_WIDTH for base in LANE_BASES
    )


def boss_hits(ram: bytes | bytearray, x: int, y: int) -> bool:
    box = boss_box(ram)
    return box is not None and abs(box[0] - x) < box[2] - BODY_MERCY and abs(box[1] - y) < box[3] - BODY_MERCY


def ship_hit(ram: bytes | bytearray) -> bool:
    if ram[SAFETY]:
        return False
    x, y = ram[SHIP_X], ram[SHIP_Y]
    return bullet_hits(ram, x, y) or foe_hits(ram, x, y) or lane_hits(ram, x) or boss_hits(ram, x, y)
