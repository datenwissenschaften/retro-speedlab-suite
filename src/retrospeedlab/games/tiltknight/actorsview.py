import pyxel

from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.tiltknight import layout as at
from retrospeedlab.games.tiltknight.ball import ball_point
from retrospeedlab.games.tiltknight.codes import BALL_MODES, CONFETTI, DUST, FEATHER, GLINT, INTRO, PLUNGE, SPARK
from retrospeedlab.games.tiltknight.draw import curled_tatu
from retrospeedlab.games.tiltknight.flippers import DIRECTIONS, SIDES, angles, tip
from retrospeedlab.games.tiltknight.palette import BRASS, GOLD, INK, MINT, MIST, ORANGE, RED, SKY, STONE, WHITE
from retrospeedlab.games.tiltknight.stage import at_belfry
from retrospeedlab.games.tiltknight.targets import gate_open
from retrospeedlab.games.tiltknight.tuning import (
    BALL_RADIUS,
    BELL_FLASH_FRAMES,
    BELL_MAX_HP,
    BELL_RADIUS,
    BELL_Y,
    DROP_X,
    DROP_Y,
    FIELD_MIDDLE,
    FLIPPER_Y,
    PLUNGE_CHARGE,
    PLUNGER_X,
    PLUNGER_Y,
    UNIT,
)

CONFETTI_COLORS = (GOLD, RED, MINT, ORANGE, SKY, WHITE)
PARTICLE_COLORS = {GLINT: WHITE, SPARK: GOLD, DUST: STONE, FEATHER: MIST}
PIVOT_RADIUS, TIP_RADIUS = 3, 2
ROLL_EVERY = 3
SPRING_BOTTOM = 236
SPRING_COILS = 5
SPRING_HALF = 4
PULL_SPAN = 6
HOLE_HALF = 6
BLINK = 8
PIP_GAP = 6
PIP_Y = 22


def draw_flipper(side: int, angle: int) -> None:
    pivot = SIDES[side][0], FLIPPER_Y
    end = tip(side, angle)
    ux, uy = DIRECTIONS[angle]
    ux *= SIDES[side][1]
    across = (-uy * PIVOT_RADIUS // UNIT, ux * PIVOT_RADIUS // UNIT)
    narrow = (-uy * TIP_RADIUS // UNIT, ux * TIP_RADIUS // UNIT)
    a = pivot[0] + across[0], pivot[1] + across[1]
    b = pivot[0] - across[0], pivot[1] - across[1]
    c = end[0] + narrow[0], end[1] + narrow[1]
    d = end[0] - narrow[0], end[1] - narrow[1]
    pyxel.tri(*a, *b, *c, MIST)
    pyxel.tri(*b, *c, *d, MIST)
    pyxel.circ(*pivot, PIVOT_RADIUS, MIST)
    pyxel.circ(*end, TIP_RADIUS, MIST)
    pyxel.line(*b, *d, WHITE)
    pyxel.circ(*pivot, 1, RED)


def draw_flippers(ram: Memory) -> None:
    for side, angle in enumerate(angles(ram)):
        draw_flipper(side, angle)


def draw_plunger(ram: Memory) -> None:
    pull = ram[at.PLUNGER] * PULL_SPAN // PLUNGE_CHARGE if ram[at.MODE] == PLUNGE else 0
    top = PLUNGER_Y + BALL_RADIUS + 1 + pull
    pyxel.rect(PLUNGER_X - SPRING_HALF, top, SPRING_HALF * 2 + 1, 2, BRASS)
    span = SPRING_BOTTOM - top - 2
    for coil in range(SPRING_COILS):
        y = top + 2 + coil * span // SPRING_COILS
        pyxel.line(PLUNGER_X - SPRING_HALF, y, PLUNGER_X + SPRING_HALF, y + span // SPRING_COILS, STONE)


def draw_ball(ram: Memory) -> None:
    x, y = ball_point(ram)
    curled_tatu(x, y, (x + y) // ROLL_EVERY)


def draw_hole(ram: Memory) -> None:
    pyxel.rect(DROP_X - HOLE_HALF, DROP_Y - 7, HOLE_HALF * 2, 3, INK)
    if ram[at.FRAME] // BLINK % 2:
        draw_ball(ram)


def draw_bell(ram: Memory) -> None:
    x, y = ram[at.BELL_X], BELL_Y
    flash = ram[at.BELL_FLASH] and ram[at.BELL_FLASH] * 2 // BELL_FLASH_FRAMES % 2 == 0
    body, rim = (WHITE, GOLD) if flash else (GOLD, BRASS) if gate_open(ram) else (MIST, STONE)
    pyxel.circ(x, y - 3, BELL_RADIUS - 3, body)
    pyxel.tri(x - BELL_RADIUS, y + BELL_RADIUS - 2, x + BELL_RADIUS, y + BELL_RADIUS - 2, x, y - 8, body)
    pyxel.rect(x - BELL_RADIUS, y + BELL_RADIUS - 4, BELL_RADIUS * 2 + 1, 3, rim)
    for offset in (-6, 0, 6):
        pyxel.tri(
            x + offset - 2,
            y - BELL_RADIUS + 1,
            x + offset + 2,
            y - BELL_RADIUS + 1,
            x + offset,
            y - BELL_RADIUS - 4,
            RED,
        )
    pyxel.line(x - 6, y - 4, x - 2, y - 2, INK)
    pyxel.line(x + 6, y - 4, x + 2, y - 2, INK)
    pyxel.rect(x - 4, y + 3, 9, 2, INK)
    pyxel.circ(x, y + BELL_RADIUS, 2, BRASS)
    for pip in range(BELL_MAX_HP):
        color = RED if pip < ram[at.BELL_HP] else STONE
        pyxel.rect(FIELD_MIDDLE - BELL_MAX_HP * PIP_GAP // 2 + pip * PIP_GAP, PIP_Y, 4, 3, color)


def particle_color(kind: int, slot: int) -> int:
    if kind == CONFETTI:
        return CONFETTI_COLORS[slot % len(CONFETTI_COLORS)]
    return PARTICLE_COLORS[kind] if kind in PARTICLE_COLORS else WHITE


def draw_particles(ram: Memory) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        base = at.PARTICLES + slot * at.PARTICLE_SIZE
        if ram[base + at.PARTICLE_LIFE]:
            color = particle_color(ram[base + at.PARTICLE_KIND], slot)
            pyxel.rect(ram[base + at.PARTICLE_X], ram[base + at.PARTICLE_Y], 2, 2, color)


def draw_actors(ram: Memory) -> None:
    if at_belfry(ram):
        draw_bell(ram)
    draw_plunger(ram)
    draw_flippers(ram)
    mode = ram[at.MODE]
    if mode == INTRO:
        draw_hole(ram)
    elif mode in BALL_MODES:
        draw_ball(ram)
    draw_particles(ram)
