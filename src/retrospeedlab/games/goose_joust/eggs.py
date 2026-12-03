from retrospeedlab.games.goose_joust.body import Gait, Ledge, move_body, place, set_velocity, spot, wrapped
from retrospeedlab.games.goose_joust.codes import CATCH, CAUGHT_POPUP, DROPLET, EGG, HATCH, POINTS, SPLASH
from retrospeedlab.games.goose_joust.effects import particle, popup
from retrospeedlab.games.goose_joust.layout import (
    BODY_GROUND,
    EGG_KIND,
    EGG_LIFE,
    EGG_SIZE,
    EGG_SLOTS,
    EGGS,
    HERO,
    SETTLED,
    TOTAL_EGGS,
)
from retrospeedlab.games.goose_joust.rivals import free_slot, hatch_rival
from retrospeedlab.games.goose_joust.score import add_score, count_up
from retrospeedlab.games.goose_joust.tuning import (
    CATCH_POINTS,
    EGG_POINTS,
    EGG_POP,
    EGG_REACH_X,
    EGG_REACH_Y,
    HATCH_FRAMES,
)
from retrospeedlab.games.shared.ram import Memory, set_word, word

EGG_BASES = tuple(EGGS + slot * EGG_SIZE for slot in range(EGG_SLOTS))
EGG_GAIT = Gait(24, 0, 0, 24)
HATCH_RETRY = 30
FRESH_FRAMES = 18
POINT_STEP = 5
SINK_DEPTH = 3
DROPS = (-5, 0, 5)


def laid(ram: Memory) -> list[int]:
    return [base for base in EGG_BASES if ram[base + EGG_KIND]]


def lay_egg(ram: bytearray, kind: int, x: int, y: int, vx: int) -> None:
    base = next((base for base in EGG_BASES if not ram[base + EGG_KIND]), None)
    if base is None:
        ram[SETTLED] += 1
        return
    place(ram, base, x, y)
    set_velocity(ram, base, vx, -EGG_POP)
    ram[base + EGG_KIND] = kind
    set_word(ram, base + EGG_LIFE, HATCH_FRAMES)


def splash(ram: bytearray, x: int, y: int) -> None:
    for dx in DROPS:
        particle(ram, x + dx, y, DROPLET, dx & 0xFF)


def settle(ram: bytearray, base: int) -> None:
    ram[base + EGG_KIND] = 0
    ram[SETTLED] += 1


def hatch(ram: bytearray, base: int) -> int:
    slot = free_slot(ram)
    if slot is None:
        set_word(ram, base + EGG_LIFE, HATCH_RETRY)
        return 0
    hatch_rival(ram, slot, ram[base + EGG_KIND], *spot(ram, base))
    ram[base + EGG_KIND] = 0
    return HATCH


def roll_egg(ram: bytearray, base: int, ledges: tuple[Ledge, ...], water: int | None, frame: int) -> int:
    set_word(ram, base + EGG_LIFE, max(0, word(ram, base + EGG_LIFE) - 1))
    if not word(ram, base + EGG_LIFE):
        return hatch(ram, base)
    move_body(ram, base, 0, False, EGG_GAIT, ledges, frame)
    x, y = spot(ram, base)
    if water is not None and y > water + SINK_DEPTH:
        settle(ram, base)
        splash(ram, x, water)
        return SPLASH
    return 0


def update_eggs(ram: bytearray, ledges: tuple[Ledge, ...], water: int | None, frame: int) -> int:
    events = 0
    for base in laid(ram):
        events |= roll_egg(ram, base, ledges, water, frame)
    return events


def gather(ram: bytearray) -> int:
    hx, hy = spot(ram, HERO)
    events = 0
    for base in laid(ram):
        x, y = spot(ram, base)
        fresh = word(ram, base + EGG_LIFE) > HATCH_FRAMES - FRESH_FRAMES
        if fresh or abs(wrapped(x - hx)) >= EGG_REACH_X or abs(y - hy) >= EGG_REACH_Y:
            continue
        caught = not ram[base + BODY_GROUND]
        points = CATCH_POINTS if caught else EGG_POINTS
        add_score(ram, points)
        popup(ram, x, y - 8, CAUGHT_POPUP if caught else POINTS, points // POINT_STEP)
        count_up(ram, TOTAL_EGGS)
        settle(ram, base)
        events |= CATCH if caught else EGG
    return events
