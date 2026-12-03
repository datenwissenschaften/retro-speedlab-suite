import pyxel

from retrospeedlab.games.milkhop import layout as at
from retrospeedlab.games.milkhop.codes import (
    CONFETTI,
    DUST,
    LOST,
    MILK,
    REVERSE_BANNER,
    SPARKLE,
    SPILL,
    SPRAY,
    SQUASHED,
)
from retrospeedlab.games.milkhop.draw import sprite
from retrospeedlab.games.milkhop.girl import girl_px
from retrospeedlab.games.milkhop.lanes import District
from retrospeedlab.games.milkhop.palette import COBBLE, LEAF, MUSTARD, NIGHT, RIPPLE, ROSE
from retrospeedlab.games.milkhop.palette import MILK as MILK_COLOR
from retrospeedlab.games.milkhop.sheet import spot
from retrospeedlab.games.milkhop.traffic import velocity
from retrospeedlab.games.milkhop.tuning import BANNER_FRAMES, LONG_HOP_FRAMES, LOST_FRAMES, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.ram import Memory

HOP_PEAK, LONG_PEAK = 7, 13
SINK_FRAMES = 18
RING_EVERY = 4
RING_SIZES = 5
CONFETTI_COLORS = (MUSTARD, ROSE, LEAF, MILK_COLOR, RIPPLE)
PARTICLE_COLORS = {MILK: MILK_COLOR, SPRAY: RIPPLE, DUST: COBBLE}
CHEVRON_BLINK = 8
CHEVRON_MARGIN = 3
CHEVRON_SIZE = 5
WASH_FRAMES = 18
WASH_SHADE = 0.45
STREAK_FRAMES = 36
STREAK = 10
STREAK_GAP = 48
SWEEP_SPEED = 4
JOLT_FRAMES = 10
JOLT_STEP = 2


def hop_spot(ram: Memory, top: int) -> tuple[int, int, int]:
    landing_y = top + ram[at.GIRL_ROW] * TILE
    if not ram[at.AIRBORNE]:
        return girl_px(ram), landing_y, 0
    frames = max(1, ram[at.AIR_FRAMES])
    flown = max(0, frames - ram[at.AIRBORNE])
    start_y = top + ram[at.HOP_FROM_ROW] * TILE
    peak = LONG_PEAK if frames == LONG_HOP_FRAMES else HOP_PEAK
    lift = 4 * peak * flown * (frames - flown) // (frames * frames)
    return girl_px(ram), start_y + (landing_y - start_y) * flown // frames, lift


def pose(ram: Memory) -> str:
    if ram[at.AIRBORNE]:
        return "Mila hopping"
    return "Mila winding up" if ram[at.WINDUP_LEFT] else "Mila"


def draw_mishap(ram: Memory, x: int, y: int) -> None:
    elapsed = LOST_FRAMES - ram[at.MODE_TIMER] if ram[at.MODE] == LOST else LOST_FRAMES
    if ram[at.DEATH] == SQUASHED:
        sprite("Mila flattened", x, y + TILE - spot("Mila flattened").height)
        return
    for ring in range(min(RING_SIZES, elapsed // RING_EVERY + 1)):
        pyxel.circb(x + TILE // 2, y + TILE // 2, 2 + ring * 2, MILK_COLOR if ring % 2 else RIPPLE)
    if elapsed < SINK_FRAMES:
        height = spot("Mila").height
        pyxel.clip(0, 0, SCREEN_WIDTH, y + TILE // 2)
        sprite("Mila", x, y + TILE - height + elapsed)
        pyxel.clip()


def draw_mila(ram: Memory, top: int) -> None:
    x, y, lift = hop_spot(ram, top)
    if ram[at.MODE] in (LOST, SPILL):
        draw_mishap(ram, x, y)
        return
    name = pose(ram)
    pyxel.elli(x + 3, y + TILE - 5, TILE - 6, 4, NIGHT)
    sprite(name, x, y + TILE - spot(name).height - lift)


def draw_particle(ram: Memory, slot: int) -> None:
    base = at.PARTICLES + slot * at.PARTICLE_SIZE
    life, particle = ram[base + at.PARTICLE_LIFE], ram[base + at.PARTICLE_KIND]
    x, y = ram[base + at.PARTICLE_X], ram[base + at.PARTICLE_Y]
    if particle == CONFETTI:
        pyxel.rect(x, y, 2, 2, CONFETTI_COLORS[(slot + life // 3) % len(CONFETTI_COLORS)])
    elif particle == SPARKLE:
        pyxel.pset(x, y, MILK_COLOR if life % 4 < 2 else MUSTARD)
    elif particle in PARTICLE_COLORS:
        pyxel.rect(x, y, 2, 2, PARTICLE_COLORS[particle])


def draw_particles(ram: Memory) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        if ram[at.PARTICLES + slot * at.PARTICLE_SIZE + at.PARTICLE_LIFE]:
            draw_particle(ram, slot)


def chevron(x: int, y: int, left: bool) -> None:
    tip, back = (x, x + CHEVRON_SIZE) if left else (x + CHEVRON_SIZE, x)
    pyxel.tri(tip, y, back, y - CHEVRON_SIZE, back, y + CHEVRON_SIZE, MUSTARD)


def reversal_elapsed(ram: Memory) -> int | None:
    if ram[at.BANNER] != REVERSE_BANNER or not ram[at.BANNER_TIMER]:
        return None
    return BANNER_FRAMES - ram[at.BANNER_TIMER]


def reversal_jolt(ram: Memory) -> int:
    elapsed = reversal_elapsed(ram)
    if elapsed is None or elapsed >= JOLT_FRAMES:
        return 0
    return (ram[at.FRAME] % 2 * 2 - 1) * JOLT_STEP


def draw_streaks(y: int, left: bool, elapsed: int) -> None:
    sweep = elapsed * SWEEP_SPEED * (-1 if left else 1)
    tail = STREAK if left else -STREAK
    span = SCREEN_WIDTH + STREAK_GAP
    for start in range(0, span, STREAK_GAP):
        x = (start + sweep) % span - STREAK_GAP // 2
        pyxel.line(x, y - 2, x + tail, y - 2, MILK_COLOR)
        pyxel.line(x, y + 2, x + tail, y + 2, MILK_COLOR)


def draw_reversal(ram: Memory, district: District, top: int) -> None:
    elapsed = reversal_elapsed(ram)
    if elapsed is None:
        return
    for row, lane in enumerate(district.lanes):
        if not lane.speed:
            continue
        y, left = top + row * TILE + TILE // 2, velocity(ram, lane) < 0
        if elapsed < WASH_FRAMES:
            pyxel.dither(WASH_SHADE * (WASH_FRAMES - elapsed) / WASH_FRAMES)
            pyxel.rect(0, y - TILE // 2, SCREEN_WIDTH, TILE, MUSTARD)
            pyxel.dither(1.0)
        if elapsed < STREAK_FRAMES:
            draw_streaks(y, left, elapsed)
        if ram[at.FRAME] // CHEVRON_BLINK % 2 == 0:
            chevron(CHEVRON_MARGIN, y, left)
            chevron(SCREEN_WIDTH - CHEVRON_MARGIN - CHEVRON_SIZE - 1, y, left)
