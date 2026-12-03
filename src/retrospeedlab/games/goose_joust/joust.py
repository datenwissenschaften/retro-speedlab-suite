from retrospeedlab.games.goose_joust.body import set_velocity, spot, velocity, wrapped
from retrospeedlab.games.goose_joust.breeds import BREEDS
from retrospeedlab.games.goose_joust.codes import CHAIN_POPUP, CLANG, DAZED, FLEE, HURT, POINTS, UNSEAT
from retrospeedlab.games.goose_joust.effects import feathers, particle, popup, shake
from retrospeedlab.games.goose_joust.eggs import lay_egg
from retrospeedlab.games.goose_joust.layout import (
    BEST_CHAIN,
    BODY_FACING,
    CHAIN,
    HERO,
    INVULNERABLE,
    RIVAL_KIND,
    RIVAL_SIZE,
    RIVAL_STATE,
    TOTAL_UNSEATED,
    UNSEATED,
)
from retrospeedlab.games.goose_joust.riders import riding
from retrospeedlab.games.goose_joust.score import add_score, count_up
from retrospeedlab.games.goose_joust.tuning import BOUNCE, HIGHER, HOP, MOST_CHAIN, REACH_X, REACH_Y
from retrospeedlab.games.shared.ram import Memory

POINT_STEP = 5
UNSEAT_SHAKE = 5
CLASH_LIFT = 8


def meets(ram: Memory, base: int) -> tuple[int, int] | None:
    hx, hy = spot(ram, HERO)
    x, y = spot(ram, base)
    dx, dy = wrapped(hx - x), hy - y
    return (dx, dy) if abs(dx) < REACH_X and abs(dy) < REACH_Y else None


def unseat(ram: bytearray, base: int) -> None:
    x, y = spot(ram, base)
    kind = ram[base + RIVAL_KIND]
    ram[CHAIN] = min(MOST_CHAIN, ram[CHAIN] + 1)
    ram[BEST_CHAIN] = max(ram[BEST_CHAIN], ram[CHAIN])
    points = BREEDS[kind].points * ram[CHAIN]
    add_score(ram, points)
    popup(ram, x, y - 14, CHAIN_POPUP if ram[CHAIN] > 1 else POINTS, points // POINT_STEP)
    lay_egg(ram, kind, x, y, velocity(ram, base)[0] // 2)
    feathers(ram, x, y - 8, BREEDS[kind].feather)
    particle(ram, x, y, FLEE, kind | ram[base + BODY_FACING] << 7)
    ram[base : base + RIVAL_SIZE] = bytes(RIVAL_SIZE)
    ram[UNSEATED] += 1
    count_up(ram, TOTAL_UNSEATED)
    set_velocity(ram, HERO, velocity(ram, HERO)[0], -HOP)
    shake(ram, UNSEAT_SHAKE)


def clash(ram: bytearray, base: int, dx: int) -> None:
    side = 1 if dx >= 0 else -1
    set_velocity(ram, HERO, side * BOUNCE, -CLASH_LIFT)
    set_velocity(ram, base, -side * BOUNCE, -CLASH_LIFT)


def joust(ram: bytearray) -> int:
    events = 0
    for base in riding(ram):
        met = meets(ram, base)
        if met is None:
            continue
        dx, dy = met
        if dy < -HIGHER or ram[base + RIVAL_STATE] == DAZED:
            unseat(ram, base)
            events |= UNSEAT
        elif dy > HIGHER and not ram[INVULNERABLE]:
            return events | HURT
        else:
            clash(ram, base, dx)
            events |= CLANG
    return events
