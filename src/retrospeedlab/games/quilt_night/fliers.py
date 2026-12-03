import math
from dataclasses import dataclass

from retrospeedlab.games.quilt_night.cloth import sewn_at
from retrospeedlab.games.quilt_night.codes import BOBBIN, DUST, FEATHER, MOTH, NOBODY, QUEEN, SNARL
from retrospeedlab.games.quilt_night.effects import burst, signal
from retrospeedlab.games.quilt_night.layout import (
    DUST_TIMER,
    FLIER_FLAP,
    FLIER_HEADING,
    FLIER_KIND,
    FLIER_SIZE,
    FLIER_SLOTS,
    FLIER_SPEED,
    FLIER_SPIN,
    FLIER_TURN,
    FLIER_X,
    FLIER_Y,
    FLIERS,
    RNG,
    SNARL_LINKS,
    SNARL_NEXT,
    SNARL_TRAIL,
)
from retrospeedlab.games.quilt_night.quilt import Flier
from retrospeedlab.games.quilt_night.tuning import BYTE_LIMIT, DUST_EVERY, QUEEN_BROOD, SUBPIXELS
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import Memory, set_word, word

HEADINGS = 16
HALF_TURN = HEADINGS // 2
UNIT = 16
VELOCITY = tuple(
    (round(math.cos(heading * math.pi / HALF_TURN) * UNIT), round(math.sin(heading * math.pi / HALF_TURN) * UNIT))
    for heading in range(HEADINGS)
)
LINK_EVERY = 3
LINK_REACH = 2
BROOD_SPEED = 12
CLOCKWISE = 1


@dataclass(slots=True, frozen=True)
class Traits:
    radius: int
    turn_every: int
    swing: int


TRAITS = {
    MOTH: Traits(4, 14, 1),
    BOBBIN: Traits(4, 0, 0),
    QUEEN: Traits(7, 10, 2),
    SNARL: Traits(3, 7, 0),
}


def flier_base(slot: int) -> int:
    return FLIERS + slot * FLIER_SIZE


def live_fliers(ram: Memory) -> list[int]:
    return [flier_base(slot) for slot in range(FLIER_SLOTS) if ram[flier_base(slot) + FLIER_KIND] != NOBODY]


def flier_spot(ram: Memory, base: int) -> tuple[int, int]:
    return word(ram, base + FLIER_X) // SUBPIXELS, word(ram, base + FLIER_Y) // SUBPIXELS


def place_flier(ram: bytearray, slot: int, flier: Flier) -> None:
    base = flier_base(slot)
    ram[base : base + FLIER_SIZE] = bytes(FLIER_SIZE)
    ram[base + FLIER_KIND], ram[base + FLIER_HEADING], ram[base + FLIER_SPEED] = flier.kind, flier.heading, flier.speed
    ram[base + FLIER_SPIN] = CLOCKWISE
    set_word(ram, base + FLIER_X, flier.x * SUBPIXELS)
    set_word(ram, base + FLIER_Y, flier.y * SUBPIXELS)
    if flier.kind == SNARL:
        for link in range(SNARL_LINKS):
            ram[SNARL_TRAIL + link * 2], ram[SNARL_TRAIL + link * 2 + 1] = flier.x, flier.y


def mirrored_x(heading: int) -> int:
    return (HALF_TURN - heading) % HEADINGS


def mirrored_y(heading: int) -> int:
    return (HEADINGS - heading) % HEADINGS


def blocked(ram: Memory, x: int, y: int, across: tuple[int, int]) -> bool:
    return any(sewn_at(ram, x + across[0] * offset, y + across[1] * offset) for offset in (-1, 0, 1))


def turn(ram: bytearray, base: int, traits: Traits) -> None:
    if not traits.turn_every:
        return
    ram[base + FLIER_TURN] = (ram[base + FLIER_TURN] + 1) % traits.turn_every
    if ram[base + FLIER_TURN]:
        return
    if traits.swing:
        change = next_random(ram, RNG) % (2 * traits.swing + 1) - traits.swing
    else:
        change = 1 if ram[base + FLIER_SPIN] == CLOCKWISE else -1
    ram[base + FLIER_HEADING] = (ram[base + FLIER_HEADING] + change) % HEADINGS


def slide(ram: bytearray, base: int, traits: Traits) -> None:
    heading, speed = ram[base + FLIER_HEADING], ram[base + FLIER_SPEED]
    dx, dy = (part * speed // UNIT for part in VELOCITY[heading])
    x, y = word(ram, base + FLIER_X), word(ram, base + FLIER_Y)
    reach, spread = traits.radius, traits.radius // 2
    if dx:
        ahead = (x + dx) // SUBPIXELS + (reach if dx > 0 else -reach)
        if blocked(ram, ahead, y // SUBPIXELS, (0, spread)):
            heading = mirrored_x(heading)
            ram[base + FLIER_SPIN] ^= CLOCKWISE
        else:
            x += dx
    if dy:
        ahead = (y + dy) // SUBPIXELS + (reach if dy > 0 else -reach)
        if blocked(ram, x // SUBPIXELS, ahead, (spread, 0)):
            heading = mirrored_y(heading)
            ram[base + FLIER_SPIN] ^= CLOCKWISE
        else:
            y += dy
    ram[base + FLIER_HEADING] = heading
    set_word(ram, base + FLIER_X, x)
    set_word(ram, base + FLIER_Y, y)


def trail_snarl(ram: bytearray, base: int) -> None:
    if ram[base + FLIER_FLAP] % LINK_EVERY:
        return
    link = ram[SNARL_NEXT] % SNARL_LINKS
    x, y = flier_spot(ram, base)
    ram[SNARL_TRAIL + link * 2], ram[SNARL_TRAIL + link * 2 + 1] = x, y
    ram[SNARL_NEXT] = (link + 1) % SNARL_LINKS


def free_slot(ram: Memory) -> int | None:
    empty = [slot for slot in range(FLIER_SLOTS) if ram[flier_base(slot) + FLIER_KIND] == NOBODY]
    return empty[0] if empty else None


def dust(ram: bytearray, queen: int) -> None:
    set_word(ram, DUST_TIMER, max(0, word(ram, DUST_TIMER) - 1))
    if word(ram, DUST_TIMER):
        return
    set_word(ram, DUST_TIMER, DUST_EVERY)
    brood = sum(ram[base + FLIER_KIND] == MOTH for base in live_fliers(ram))
    slot = free_slot(ram)
    if brood >= QUEEN_BROOD or slot is None:
        return
    x, y = flier_spot(ram, queen)
    place_flier(ram, slot, Flier(MOTH, x, y, next_random(ram, RNG) % HEADINGS, BROOD_SPEED))
    burst(ram, (x, y), FEATHER, 8, 2)
    signal(ram, DUST)


def move_fliers(ram: bytearray) -> None:
    for base in live_fliers(ram):
        kind = ram[base + FLIER_KIND]
        traits = TRAITS[kind]
        ram[base + FLIER_FLAP] = (ram[base + FLIER_FLAP] + 1) & BYTE_LIMIT
        turn(ram, base, traits)
        slide(ram, base, traits)
        if kind == SNARL:
            trail_snarl(ram, base)
        if kind == QUEEN:
            dust(ram, base)


def snarl_links(ram: Memory) -> list[tuple[int, int]]:
    return [(ram[SNARL_TRAIL + link * 2], ram[SNARL_TRAIL + link * 2 + 1]) for link in range(SNARL_LINKS)]


def touches(spot: tuple[int, int], reach: int, thread: list[tuple[int, int]]) -> bool:
    return any((spot[0] - x) ** 2 + (spot[1] - y) ** 2 <= reach * reach for x, y in thread)


def thread_hit(ram: Memory, thread: list[tuple[int, int]], slack: int) -> bool:
    for base in live_fliers(ram):
        kind = ram[base + FLIER_KIND]
        if touches(flier_spot(ram, base), TRAITS[kind].radius + slack, thread):
            return True
        if kind == SNARL and any(touches(link, LINK_REACH + slack, thread) for link in snarl_links(ram)):
            return True
    return False
