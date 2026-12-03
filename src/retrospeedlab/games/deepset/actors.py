import pyxel

from retrospeedlab.games.deepset import layout as at
from retrospeedlab.games.deepset.body import block_spot, hero_pixel
from retrospeedlab.games.deepset.codes import (
    ALIVE,
    CHIP,
    DROP,
    DUST,
    DYING,
    EMBER,
    ENCASED,
    FLIT,
    GLINT,
    GRUB,
    PUFF,
    SNAPPER,
    SPARK,
)
from retrospeedlab.games.deepset.depths import current_depth
from retrospeedlab.games.deepset.draw import glow, silhouette, sprite
from retrospeedlab.games.deepset.motion import foe_heading_left, foe_spot
from retrospeedlab.games.deepset.palette import ASH, BONE, GOLD, NIGHT, ORANGE, SAND, SKY, STONE
from retrospeedlab.games.deepset.pellets import pellet_spot
from retrospeedlab.games.deepset.tuning import (
    HERO_HEIGHT,
    HERO_WIDTH,
    MERCY_FRAMES,
    PARTICLE_SCALE,
    PLAYFIELD_TOP,
    TRAIL_FRAMES,
    VIEW_HEIGHT,
)
from retrospeedlab.games.shared.ram import word

STRIDE_FRAMES = 5
STRIDE_LOOKS = ("Tam stride", "Tam stand", "Tam pass", "Tam stand")
HURT_LOOK = 14
BLINK = 4
FOE_LOOKS = {PUFF: "Puff", GRUB: "Grub", SNAPPER: "Snapper", FLIT: "Flit"}
FOE_FLAP = 10
TRAIL_RAMP = (BONE, SKY, ASH, STONE)
PARTICLE_COLORS = {
    DUST: (ASH, STONE),
    SPARK: (GOLD, ORANGE),
    CHIP: (BONE, ASH),
    EMBER: (ORANGE, GOLD),
    DROP: (SKY, BONE),
    GLINT: (GOLD, BONE),
}


def tam_look(ram: bytes) -> str:
    if ram[at.IFRAMES] > MERCY_FRAMES - HURT_LOOK:
        return "Tam hurt"
    if ram[at.MUZZLE]:
        return "Tam fire"
    if ram[at.DIVING]:
        return "Tam dive"
    if not ram[at.GROUNDED]:
        return "Tam fall"
    if ram[at.STRIDE]:
        return STRIDE_LOOKS[ram[at.STRIDE] // STRIDE_FRAMES % len(STRIDE_LOOKS)]
    return "Tam stand"


def draw_trail(ram: bytes, camera: int) -> None:
    for slot in range(at.TRAIL_POINTS):
        base = at.TRAIL + slot * at.TRAIL_SIZE
        life = ram[base + at.TRAIL_LIFE]
        if not life:
            continue
        silhouette(TRAIL_RAMP[min(len(TRAIL_RAMP) - 1, (TRAIL_FRAMES - life) * len(TRAIL_RAMP) // TRAIL_FRAMES)])
        pyxel.dither(life / TRAIL_FRAMES)
        sprite("Tam dive", ram[base + at.TRAIL_X] - 1, PLAYFIELD_TOP + word(ram, base + at.TRAIL_Y) - camera, False)
        pyxel.dither(1.0)
        pyxel.pal()


def draw_tam(ram: bytes, camera: int, frame: int) -> None:
    if ram[at.MODE] == DYING:
        return
    if ram[at.IFRAMES] and frame // BLINK % 2:
        return
    x, y = hero_pixel(ram)
    top = PLAYFIELD_TOP + y - camera
    if ram[at.MUZZLE]:
        glow(x + HERO_WIDTH // 2, top + HERO_HEIGHT + 2, 4 + ram[at.MUZZLE], BONE, 0.5)
    sprite(tam_look(ram), x - 1, top, bool(ram[at.FACING]))


def draw_foes(ram: bytes, camera: int, frame: int) -> None:
    depth = current_depth(ram)
    clock = word(ram, at.DEPTH_CLOCK)
    for slot in depth.nearby(camera + VIEW_HEIGHT // 2, VIEW_HEIGHT):
        state = ram[at.FOES + slot * at.FOE_SIZE + at.FOE_STATE]
        if state == ENCASED:
            left, top = block_spot(ram, slot)
            sprite("Stone", left, PLAYFIELD_TOP + top - camera, False)
            continue
        if state != ALIVE:
            continue
        foe = depth.foes[slot]
        x, y = foe_spot(foe, clock)
        flap = (frame + foe.phase) // FOE_FLAP % 2 + 1
        name = f"{FOE_LOOKS[foe.kind]} {flap}" if foe.kind in FOE_LOOKS else f"Spitter {flap}"
        sprite(name, x - 1, PLAYFIELD_TOP + y - 1 - camera, foe_heading_left(foe, clock))


def draw_shots(ram: bytes, camera: int, frame: int) -> None:
    for slot in range(at.GLOB_SLOTS):
        base = at.GLOBS + slot * at.GLOB_SIZE
        if ram[base + at.GLOB_LIFE]:
            x, y = ram[base + at.GLOB_X], PLAYFIELD_TOP + word(ram, base + at.GLOB_Y) - camera
            pyxel.line(x, y - 6, x, y, SAND)
            sprite("Glob", x - 2, y, False)
    for slot in range(at.PELLET_SLOTS):
        base = at.PELLETS + slot * at.PELLET_SIZE
        if ram[base + at.PELLET_LIFE]:
            px, py = pellet_spot(ram, base)
            glow(px, PLAYFIELD_TOP + py - camera, 4, ORANGE, 0.3 + frame % 2 * 0.2)
            sprite("Pellet", px - 2, PLAYFIELD_TOP + py - 2 - camera, False)


def draw_particles(ram: bytes, camera: int, frame: int) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        base = at.PARTICLES + slot * at.PARTICLE_SIZE
        life = ram[base + at.PARTICLE_LIFE]
        if not life:
            continue
        x = word(ram, base + at.PARTICLE_X) // PARTICLE_SCALE
        y = PLAYFIELD_TOP + word(ram, base + at.PARTICLE_Y) // PARTICLE_SCALE - camera
        colors = PARTICLE_COLORS[ram[base + at.PARTICLE_KIND]]
        color = colors[(life + frame) // 3 % 2]
        if life > 8:
            pyxel.rect(x, y, 2, 2, color)
        else:
            pyxel.pset(x, y, color if life % 2 else NIGHT)
