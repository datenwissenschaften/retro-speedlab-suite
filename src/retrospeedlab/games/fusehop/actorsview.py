import pyxel

from retrospeedlab.games.fusehop import layout as at
from retrospeedlab.games.fusehop.borer import borer_active
from retrospeedlab.games.fusehop.codes import CONFETTI, CRAWLER, DUST, LOST, SHARD, SPARK, STEPS
from retrospeedlab.games.fusehop.draw import sprite
from retrospeedlab.games.fusehop.fieldview import draw_jar, draw_wick
from retrospeedlab.games.fusehop.foes import SLOTS, alive
from retrospeedlab.games.fusehop.grid import screen_point
from retrospeedlab.games.fusehop.jars import live_slots
from retrospeedlab.games.fusehop.palette import (
    CLAY,
    CREAM,
    ICE,
    INK,
    MINT,
    OCHRE,
    PLANK,
    RUST,
    SHADOW,
    SKY,
    STONE,
)
from retrospeedlab.games.fusehop.sheet import DIRECTION_NAMES
from retrospeedlab.games.fusehop.stage import at_borer, current_chamber
from retrospeedlab.games.fusehop.tuning import BORER_SIZE, TILE
from retrospeedlab.games.shared.ram import Memory

HERO_HALF = 7
FOE_HALF = 6
BLINK = 4
HOP_LIFT = 10
LIFT_PER_FRAME = 3
CONFETTI_COLORS = (OCHRE, MINT, ICE, CREAM, CLAY, SKY)
PARTICLE_COLORS = {DUST: STONE, SPARK: CREAM, SHARD: PLANK}
TREAD = 6
DRILL_LENGTH = 12
STRIPE_GAP = 4


def hop_lift(ram: Memory) -> int:
    return min(HOP_LIFT, ram[at.AIRBORNE] * LIFT_PER_FRAME)


def draw_hero(ram: Memory) -> None:
    x, y = screen_point((ram[at.HERO_X], ram[at.HERO_Y]))
    if ram[at.MODE] == LOST and ram[at.FRAME] // BLINK % 2:
        pyxel.circ(x, y, HERO_HALF, RUST)
        return
    facing = DIRECTION_NAMES[ram[at.FACING] % len(DIRECTION_NAMES)]
    if ram[at.AIRBORNE]:
        pyxel.elli(x - 5, y + 3, 11, 5, INK)
        sprite(f"Ottie fly {facing}", x - HERO_HALF, y - HERO_HALF - hop_lift(ram))
        return
    stepping = ram[at.MOVING] and ram[at.STRIDE] // 4 % 2
    sprite(f"Ottie step {facing}" if stepping else f"Ottie {facing}", x - HERO_HALF, y - HERO_HALF)


def draw_foes(ram: Memory) -> None:
    for slot in SLOTS:
        if not alive(ram, slot):
            continue
        x, y = screen_point((ram[slot + at.FOE_X], ram[slot + at.FOE_Y]))
        name = "Crawler" if ram[slot + at.FOE_KIND] == CRAWLER else "Darter"
        stepping = (ram[slot + at.FOE_X] + ram[slot + at.FOE_Y]) // 4 % 2
        facing = DIRECTION_NAMES[ram[slot + at.FOE_DIRECTION] % len(DIRECTION_NAMES)]
        sprite(f"{name} step {facing}" if stepping else f"{name} {facing}", x - FOE_HALF, y - FOE_HALF)


def borer_heading(ram: Memory) -> int:
    path = current_chamber(ram).borer_path
    goal_x, goal_y = path[ram[at.BORER_LEG] % len(path)]
    delta_x, delta_y = goal_x * TILE - ram[at.BORER_X], goal_y * TILE - ram[at.BORER_Y]
    step = ((delta_x > 0) - (delta_x < 0), (delta_y > 0) - (delta_y < 0))
    return STEPS.index(step) if step in STEPS else 1


def draw_drill(center: tuple[int, int], heading: int, frame: int) -> None:
    step_x, step_y = STEPS[heading]
    side_x, side_y = step_y, step_x
    half = BORER_SIZE // 2
    base_x, base_y = center[0] + step_x * (half - 4), center[1] + step_y * (half - 4)
    tip = (base_x + step_x * DRILL_LENGTH, base_y + step_y * DRILL_LENGTH)
    wide = half - 6
    left = (base_x + side_x * wide, base_y + side_y * wide)
    right = (base_x - side_x * wide, base_y - side_y * wide)
    pyxel.tri(*left, *right, *tip, OCHRE)
    for along in range(frame % STRIPE_GAP, DRILL_LENGTH, STRIPE_GAP):
        reach = wide * (DRILL_LENGTH - along) // DRILL_LENGTH
        x, y = base_x + step_x * along, base_y + step_y * along
        pyxel.line(x + side_x * reach, y + side_y * reach, x - side_x * reach // 3, y - side_y * reach // 3, CREAM)


def draw_vent(center: tuple[int, int], frame: int) -> None:
    pulse = frame // BLINK % 2
    pyxel.circ(*center, 7, CREAM if pulse else OCHRE)
    pyxel.circb(*center, 7 + pulse, RUST)
    for puff in range(3):
        rise = (frame + puff * 7) % 14
        pyxel.circ(center[0] - 8 + puff * 8, center[1] - 12 - rise, 2, STONE)


def draw_borer(ram: Memory) -> None:
    left, top = screen_point((ram[at.BORER_X], ram[at.BORER_Y]))
    heading = borer_heading(ram)
    vertical = heading < 2
    pyxel.rect(left, top, BORER_SIZE, BORER_SIZE, SHADOW)
    for offset in range(-(ram[at.FRAME] % TREAD), BORER_SIZE, TREAD):
        if 0 <= offset < BORER_SIZE:
            if vertical:
                pyxel.line(left, top + offset, left + 3, top + offset, STONE)
                pyxel.line(left + BORER_SIZE - 4, top + offset, left + BORER_SIZE - 1, top + offset, STONE)
            else:
                pyxel.line(left + offset, top, left + offset, top + 3, STONE)
                pyxel.line(left + offset, top + BORER_SIZE - 4, left + offset, top + BORER_SIZE - 1, STONE)
    pyxel.rect(left + 5, top + 5, BORER_SIZE - 10, BORER_SIZE - 10, RUST)
    pyxel.rectb(left + 5, top + 5, BORER_SIZE - 10, BORER_SIZE - 10, CLAY)
    center = (left + BORER_SIZE // 2, top + BORER_SIZE // 2)
    if ram[at.BORER_VENT]:
        draw_vent(center, ram[at.FRAME])
    else:
        pyxel.circ(*center, 5, SKY if ram[at.BORER_HP] > 2 else OCHRE)
        pyxel.circb(*center, 5, INK)
    draw_drill(center, heading, 0 if ram[at.BORER_VENT] else ram[at.FRAME])
    if ram[at.BORER_FLASH] and ram[at.FRAME] // 2 % 2:
        pyxel.rectb(left, top, BORER_SIZE, BORER_SIZE, CREAM)
        pyxel.rectb(left + 1, top + 1, BORER_SIZE - 2, BORER_SIZE - 2, CREAM)


def particle_color(kind: int, slot: int) -> int:
    if kind == CONFETTI:
        return CONFETTI_COLORS[slot % len(CONFETTI_COLORS)]
    return PARTICLE_COLORS[kind]


def draw_particles(ram: Memory) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        base = at.PARTICLES + slot * at.PARTICLE_SIZE
        if ram[base + at.PARTICLE_LIFE]:
            color = particle_color(ram[base + at.PARTICLE_KIND], slot)
            pyxel.rect(ram[base + at.PARTICLE_X], ram[base + at.PARTICLE_Y], 2, 2, color)


def draw_actors(ram: Memory) -> None:
    draw_foes(ram)
    if at_borer(ram) and borer_active(ram):
        draw_borer(ram)
    for slot in live_slots(ram):
        draw_jar(ram, slot)
    draw_hero(ram)
    for slot in live_slots(ram):
        draw_wick(ram, slot)
    draw_particles(ram)
