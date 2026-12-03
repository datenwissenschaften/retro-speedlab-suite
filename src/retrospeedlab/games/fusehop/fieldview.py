import pyxel

from retrospeedlab.games.fusehop import layout as at
from retrospeedlab.games.fusehop.blast import BLAST_SLOT_ADDRESSES
from retrospeedlab.games.fusehop.codes import (
    CRATE,
    LIFT,
    LOCKED_LIFT,
    MORE_JARS,
    PIN,
    PIT,
    QUICK_FUSE,
    ROCK,
    SPIKES,
    STEPS,
)
from retrospeedlab.games.fusehop.draw import sprite
from retrospeedlab.games.fusehop.grid import kind, screen_point, spike_phase, tile_center
from retrospeedlab.games.fusehop.jars import jar_point, live_slots
from retrospeedlab.games.fusehop.palette import (
    CLAY,
    CREAM,
    DEEP,
    ICE,
    INK,
    OCHRE,
    ROCK_TINTS,
    ROCKY,
    RUST,
    SHADOW,
    SKY,
    STONE,
)
from retrospeedlab.games.fusehop.rockart import blast_zone, rock_detail, wall_shadow
from retrospeedlab.games.fusehop.stage import cleared, in_endless, mine_index
from retrospeedlab.games.fusehop.tuning import (
    BLAST_FRAMES,
    CHAMBERS_PER_MINE,
    COLUMNS,
    FIELD_HEIGHT,
    FIELD_LEFT,
    FIELD_TOP,
    FIELD_WIDTH,
    HALF_TILE,
    SPIKE_WARNING,
    TILE,
    TILES,
)
from retrospeedlab.games.shared.ram import Memory

TILE_SPRITES = {ROCK: "Rock", CRATE: "Crate", LIFT: "Lift", PIN: "Pin"}
PICKUP_SPRITES = {MORE_JARS: "More jars", QUICK_FUSE: "Quick fuse"}
BLINK = 4
PICKUP_BOB = 12
SPECKLE_SPREAD = 37
JAR_HALF = (6, 7)
WICK_COLORS = (CREAM, ICE, OCHRE)
LOW_FUSE = 16
RING_BASE = 3
RING_STEP = 6
BLOOM_RADIUS = 22
PUFF_RADIUS = 7


def mine_look(ram: Memory) -> int:
    if in_endless(ram):
        return cleared(ram) // CHAMBERS_PER_MINE % len(ROCK_TINTS)
    return mine_index(ram)


def tile_corner(tile: int) -> tuple[int, int]:
    row, column = divmod(tile, COLUMNS)
    return FIELD_LEFT + column * TILE, FIELD_TOP + row * TILE


def draw_pit(x: int, y: int) -> None:
    pyxel.rect(x + 1, y + 1, TILE - 2, TILE - 2, INK)
    pyxel.rectb(x + 1, y + 1, TILE - 2, TILE - 2, SHADOW)
    pyxel.line(x + 3, y + 2, x + TILE - 4, y + 2, ROCKY)


def draw_spikes(ram: Memory, x: int, y: int) -> None:
    up, left = spike_phase(ram)
    warned = not up and left <= SPIKE_WARNING and ram[at.FRAME] // BLINK % 2
    sprite("Spikes up" if up else "Spikes down", x, y)
    if warned:
        pyxel.rectb(x + 1, y + 1, TILE - 2, TILE - 2, RUST)


def draw_locked_lift(x: int, y: int) -> None:
    sprite("Lift", x, y)
    pyxel.line(x + 1, y + 1, x + TILE - 2, y + TILE - 2, STONE)
    pyxel.line(x + TILE - 2, y + 1, x + 1, y + TILE - 2, STONE)
    pyxel.rect(x + HALF_TILE - 3, y + HALF_TILE - 2, 6, 5, RUST)
    pyxel.rectb(x + HALF_TILE - 2, y + HALF_TILE - 5, 4, 4, STONE)


def draw_floor(tile: int, x: int, y: int) -> None:
    speck = tile * SPECKLE_SPREAD % (TILE * TILE)
    pyxel.pset(x + speck % TILE, y + speck // TILE, SHADOW)
    pyxel.pset(x + (speck // 3) % TILE, y + (speck // 7) % TILE, SHADOW)


def draw_tiles(ram: Memory) -> None:
    pyxel.rect(FIELD_LEFT, FIELD_TOP, FIELD_WIDTH, FIELD_HEIGHT, DEEP)
    look = mine_look(ram)
    body, light = ROCK_TINTS[look]
    for tile in range(TILES):
        here = kind(ram, tile)
        x, y = tile_corner(tile)
        if here == ROCK:
            pyxel.pal(ROCKY, body)
            pyxel.pal(STONE, light)
            sprite("Rock", x, y)
            pyxel.pal()
            rock_detail(look, x, y, tile, ram[at.FRAME])
        elif here in TILE_SPRITES:
            sprite(TILE_SPRITES[here], x, y)
        elif here == LOCKED_LIFT:
            draw_locked_lift(x, y)
        elif here == PIT:
            draw_pit(x, y)
        elif here == SPIKES:
            draw_spikes(ram, x, y)
        else:
            draw_floor(tile, x, y)
        if here != ROCK and tile >= COLUMNS and kind(ram, tile - COLUMNS) == ROCK:
            wall_shadow(x, y)
        if here in PICKUP_SPRITES:
            bob = ram[at.FRAME] // PICKUP_BOB % 2
            pyxel.circb(x + HALF_TILE, y + HALF_TILE, HALF_TILE - 1, OCHRE if bob else CLAY)
            sprite(PICKUP_SPRITES[here], x + 3, y + 3 - bob)


def draw_jar(ram: Memory, slot: int) -> None:
    x, y = screen_point(jar_point(ram, slot))
    fuse = ram[slot + at.JAR_FUSE]
    hot = fuse <= LOW_FUSE and ram[at.FRAME] // (BLINK // 2) % 2
    if hot:
        pyxel.pal(CLAY, RUST)
    sprite("Jar", x - JAR_HALF[0], y - JAR_HALF[1] + 1)
    pyxel.pal()


def draw_wick(ram: Memory, slot: int) -> None:
    x, y = screen_point(jar_point(ram, slot))
    fuse = ram[slot + at.JAR_FUSE]
    pyxel.circb(x, y, RING_BASE + fuse // RING_STEP, RUST if fuse <= LOW_FUSE else OCHRE)
    wick = WICK_COLORS[(ram[at.FRAME] + slot) % len(WICK_COLORS)]
    pyxel.pset(x - 1 + ram[at.FRAME] % 3, y - JAR_HALF[1] - 1, wick)
    pyxel.pset(x, y - JAR_HALF[1] - 2 - ram[at.FRAME] // 2 % 2, CREAM)


def draw_blast(ram: Memory, slot: int) -> None:
    timer = ram[slot + at.BLAST_TIMER]
    x, y = screen_point(tile_center(ram[slot + at.BLAST_TILE]))
    grown = BLAST_FRAMES - timer
    radius = min(BLOOM_RADIUS, 6 + grown * 3)
    pyxel.circ(x, y, radius, OCHRE if timer > BLAST_FRAMES // 2 else CLAY)
    pyxel.circ(x, y, max(2, radius - 6), CREAM if timer > BLAST_FRAMES // 3 else OCHRE)
    for step_x, step_y in STEPS:
        puff = max(1, PUFF_RADIUS - grown // 3)
        pyxel.circ(x + step_x * TILE, y + step_y * TILE, puff, CREAM)
        pyxel.circb(x + (step_x + step_y) * TILE, y + (step_y - step_x) * TILE, puff, OCHRE)


def draw_field(ram: Memory) -> None:
    draw_tiles(ram)
    for slot in live_slots(ram):
        x, y = tile_corner(ram[slot + at.JAR_TILE])
        blast_zone(x, y, ram[slot + at.JAR_FUSE] <= LOW_FUSE)
    for slot in BLAST_SLOT_ADDRESSES:
        if ram[slot + at.BLAST_TIMER]:
            draw_blast(ram, slot)
    pyxel.rectb(FIELD_LEFT - 1, FIELD_TOP - 1, FIELD_WIDTH + 2, FIELD_HEIGHT + 2, SKY)
