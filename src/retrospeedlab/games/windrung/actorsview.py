import pyxel

from retrospeedlab.games.shared.pad import A, B
from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.windrung import layout as at
from retrospeedlab.games.windrung.balloon import balloon_point
from retrospeedlab.games.windrung.codes import CONFETTI, FLAME, LOST, PAPER, PUFF, SHARD
from retrospeedlab.games.windrung.draw import sprite
from retrospeedlab.games.windrung.palette import BRICK, GOLD, GRASS, MIST, PALE, PEACH, STRAW, WHITE
from retrospeedlab.games.windrung.tuning import LOST_FRAMES

BALLOON_LEFT, BALLOON_TOP = 9, 16
CONFETTI_COLORS = (GOLD, BRICK, PALE, GRASS, WHITE, PEACH)
PARTICLE_COLORS = {SHARD: BRICK, PAPER: WHITE, PUFF: MIST, FLAME: GOLD}
FLICKER = 3
PUFF_EVERY = 8
CHUTE_RADIUS = 7
FALL_SLOWDOWN = 3


def draw_burner(x: int, y: int, frame: int) -> None:
    sprite("Flame tall" if frame // FLICKER % 2 else "Flame", x - 2, y - 1)


def draw_vent(x: int, y: int, frame: int) -> None:
    rise = frame % PUFF_EVERY
    pyxel.circ(x - 1, y - BALLOON_TOP - 1 - rise, 2 + rise // 4, MIST)


def draw_fall(ram: Memory, x: int, y: int) -> None:
    drop = (LOST_FRAMES - ram[at.MODE_TIMER]) // FALL_SLOWDOWN
    if ram[at.MODE_TIMER] > LOST_FRAMES - 6:
        pyxel.circ(x, y - 3, 9 - (LOST_FRAMES - ram[at.MODE_TIMER]), WHITE)
        return
    top = y + drop
    pyxel.elli(x - CHUTE_RADIUS - 1, top - 3, 2 * CHUTE_RADIUS + 3, 6, WHITE)
    pyxel.line(x - CHUTE_RADIUS, top, x - 3, top + 7, WHITE)
    pyxel.line(x + CHUTE_RADIUS, top, x + 3, top + 7, WHITE)
    sprite("Basket", x - 4, top + 6)


def draw_balloon(ram: Memory) -> None:
    x, y = balloon_point(ram)
    if ram[at.MODE] == LOST:
        draw_fall(ram, x, y)
        return
    held = ram[at.PREVIOUS_BUTTONS]
    venting = bool(held & B) and not held & A
    sprite("Balloon vent" if venting else "Balloon", x - BALLOON_LEFT, y - BALLOON_TOP)
    if held & A:
        draw_burner(x, y, ram[at.FRAME])
    elif venting:
        draw_vent(x, y, ram[at.FRAME])


def draw_particles(ram: Memory) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        base = at.PARTICLES + slot * at.PARTICLE_SIZE
        life = ram[base + at.PARTICLE_LIFE]
        if not life:
            continue
        x, y = word(ram, base + at.PARTICLE_X), ram[base + at.PARTICLE_Y]
        particle = ram[base + at.PARTICLE_KIND]
        if particle == CONFETTI:
            pyxel.rect(x, y, 2, 2, CONFETTI_COLORS[(slot + life // 4) % len(CONFETTI_COLORS)])
        elif particle == PAPER:
            pyxel.rect(x, y, 3, 2, WHITE)
            pyxel.pset(x + 1, y, STRAW)
        elif particle in PARTICLE_COLORS:
            pyxel.rect(x, y, 2, 2, PARTICLE_COLORS[particle])
