import pyxel

from retrospeedlab.games.floeporter import layout as at
from retrospeedlab.games.floeporter.board import crates, kind, neighbor
from retrospeedlab.games.floeporter.codes import CONFETTI, DOCK, DOWN, ICE, MELT, RIDGE, SHARD, SNOW, SPARKLE, THIN
from retrospeedlab.games.floeporter.draw import flipped, sprite
from retrospeedlab.games.floeporter.palette import AURORA, FROST, GREEN, RED, ROPE, SLATE, STONE, WAVE, WHITE
from retrospeedlab.games.floeporter.tuning import (
    CELLS,
    COLUMNS,
    FIELD_LEFT,
    FIELD_TOP,
    MELT_FRAMES,
    SLIDE_FRAMES,
    STEP_FRAMES,
    TILE,
)
from retrospeedlab.games.shared.ram import Memory

TILE_SPRITES = {ICE: "Ice", SNOW: "Snow", THIN: "Thin ice", RIDGE: "Ridge", DOCK: "Dock"}
THIN_SPRITE = TILE_SPRITES[THIN]
CLIFF = 4
SINK_RATE = 4
BOB = 1
CONFETTI_COLORS = (ROPE, RED, GREEN, AURORA, WHITE, WAVE)
FACINGS = (("Ilka back", False), ("Ilka front", False), ("Ilka side", True), ("Ilka side", False))


def corner(index: int) -> tuple[int, int]:
    row, column = divmod(index, COLUMNS)
    return FIELD_LEFT + column * TILE, FIELD_TOP + row * TILE


def solid(ram: Memory, index: int | None) -> bool:
    return index is not None and kind(ram, index) in TILE_SPRITES


def thawing(ram: Memory) -> bool:
    return ram[at.MODE] == MELT and ram[at.MODE_TIMER] < MELT_FRAMES // 2


def draw_tiles(ram: Memory) -> None:
    for index in range(CELLS):
        if not solid(ram, index):
            continue
        x, y = corner(index)
        if not solid(ram, neighbor(index, DOWN)):
            pyxel.rect(x, y + TILE, TILE, CLIFF, SLATE)
            pyxel.line(x, y + TILE + CLIFF - 1, x + TILE - 1, y + TILE + CLIFF - 1, STONE)
        sprite(THIN_SPRITE if thawing(ram) and kind(ram, index) == ICE else TILE_SPRITES[kind(ram, index)], x, y)


def elapsed(ram: Memory) -> int:
    return ram[at.ANIM_FRAMES] - ram[at.LOCK] if ram[at.ANIM_FRAMES] and ram[at.LOCK] else -1


def between(start: int, end: int, pixels: int, length: int) -> tuple[int, int]:
    (x0, y0), (x1, y1) = corner(start), corner(end)
    if not length:
        return x1, y1
    return x0 + (x1 - x0) * pixels // length, y0 + (y1 - y0) * pixels // length


def crate_travel(frames: int, length: int) -> int:
    if frames < STEP_FRAMES:
        return frames * TILE // STEP_FRAMES
    return min(length, TILE + (frames - STEP_FRAMES) * TILE // SLIDE_FRAMES)


def crate_spot(ram: Memory, index: int) -> tuple[int, int]:
    frames = elapsed(ram)
    if frames < 0 or index != ram[at.CRATE_TO] or ram[at.CRATE_FROM] == ram[at.CRATE_TO]:
        return corner(index)
    start, end = corner(ram[at.CRATE_FROM]), corner(index)
    length = abs(end[0] - start[0]) + abs(end[1] - start[1])
    return between(ram[at.CRATE_FROM], index, crate_travel(frames, length), length)


def draw_crates(ram: Memory) -> None:
    for index in crates(ram):
        x, y = crate_spot(ram, index)
        sprite("Docked crate" if kind(ram, index) == DOCK and (x, y) == corner(index) else "Crate", x, y)


def porter_spot(ram: Memory) -> tuple[int, int]:
    frames = elapsed(ram)
    if frames < 0 or frames >= STEP_FRAMES:
        return corner(ram[at.PORTER])
    x, y = between(ram[at.ANIM_FROM], ram[at.PORTER], frames * TILE // STEP_FRAMES, TILE)
    return x, y - BOB


def sunk(ram: Memory) -> int:
    return min(TILE, (MELT_FRAMES - ram[at.MODE_TIMER]) // SINK_RATE) if ram[at.MODE] == MELT else 0


def draw_porter(ram: Memory) -> None:
    x, y = porter_spot(ram)
    name, mirrored = FACINGS[ram[at.FACING] % len(FACINGS)]
    pyxel.clip(x, y - TILE, TILE, TILE * 2)
    (flipped if mirrored else sprite)(name, x, y + sunk(ram))
    pyxel.clip()


def draw_particle(ram: Memory, slot: int) -> None:
    base = at.PARTICLES + slot * at.PARTICLE_SIZE
    life, particle = ram[base + at.PARTICLE_LIFE], ram[base + at.PARTICLE_KIND]
    x, y = ram[base + at.PARTICLE_X], ram[base + at.PARTICLE_Y]
    if particle == CONFETTI:
        pyxel.rect(x, y, 2, 2, CONFETTI_COLORS[(slot + life // 3) % len(CONFETTI_COLORS)])
    elif particle == SHARD:
        pyxel.rect(x, y, 2, 2, FROST)
    elif particle == SPARKLE:
        pyxel.pset(x, y, WHITE if life % 4 < 2 else ROPE)
    else:
        pyxel.pset(x, y, WAVE)


def draw_particles(ram: Memory) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        if ram[at.PARTICLES + slot * at.PARTICLE_SIZE + at.PARTICLE_LIFE]:
            draw_particle(ram, slot)


def draw_room(ram: Memory) -> None:
    draw_tiles(ram)
    draw_crates(ram)
    draw_porter(ram)
    draw_particles(ram)
