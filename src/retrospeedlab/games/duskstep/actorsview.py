import pyxel

from retrospeedlab.games.duskstep import layout as at
from retrospeedlab.games.duskstep.codes import CONFETTI, DUST, FEATHER, LOST, MIDNIGHT, SHARD, SPARK, SPIKED, STAR
from retrospeedlab.games.duskstep.collide import solid_box
from retrospeedlab.games.duskstep.draw import sprite, tinted
from retrospeedlab.games.duskstep.fox import camera, fox_px, fox_py, layer
from retrospeedlab.games.duskstep.magpie import magpie_px
from retrospeedlab.games.duskstep.palette import COBBLE as COBBLE_COLOR
from retrospeedlab.games.duskstep.palette import CREAM, LEAF, MOON, NIGHT, ROSE, STONE, SUN
from retrospeedlab.games.duskstep.tuning import BAND_HEIGHT, BAND_TOPS, MOST_COMBO, SCREEN_WIDTH
from retrospeedlab.games.shared.ram import Memory, signed_word

SPRITE_LEFT, SPRITE_TOP = 3, 2
STRIDE_EVERY = 5
TRAIL_GAP = 7
DAZE_RADIUS = 6
CONFETTI_COLORS = (SUN, ROSE, LEAF, CREAM, MOON)
PARTICLE_COLORS = {DUST: COBBLE_COLOR, SHARD: ROSE}
FLAP_EVERY = 6
MAGPIE_BOB = 8
FLIGHT_Y = 30
ARROW_SIZE = 5


def pose(ram: Memory) -> str:
    if not ram[at.GROUNDED]:
        return "Vesper jumping" if signed_word(ram, at.FOX_VY) < 0 else "Vesper falling"
    if ram[at.LANDING_SQUASH] or ram[at.STUMBLING]:
        return "Vesper striding"
    pace = max(2, STRIDE_EVERY - ram[at.COMBO] // 3)
    return "Vesper running" if ram[at.FRAME] // pace % 2 else "Vesper striding"


def fox_spot(ram: Memory, band: int) -> tuple[int, int]:
    return fox_px(ram) - camera(ram) - SPRITE_LEFT, BAND_TOPS[band] + fox_py(ram) - SPRITE_TOP


def dazed(x: int, y: int, frame: int) -> None:
    for index in range(3):
        angle = (frame * 9 + index * 120) % 360
        pyxel.pset(x + 8 + int(DAZE_RADIUS * pyxel.cos(angle)), y + 2 + int(2 * pyxel.sin(angle)), SUN)


def draw_ghost(ram: Memory) -> None:
    other = 1 - layer(ram)
    x, y = fox_spot(ram, other)
    blocked = solid_box(ram, other, fox_px(ram), fox_py(ram)) or ram[at.BLOCKED_TIMER]
    pyxel.dither(0.5)
    tinted(pose(ram), x, y, ROSE if blocked else MOON if other else NIGHT)
    pyxel.dither(1.0)
    if blocked and ram[at.FRAME] // 4 % 2:
        pyxel.line(x + 4, y + 4, x + 12, y + 12, ROSE)
        pyxel.line(x + 12, y + 4, x + 4, y + 12, ROSE)


def draw_fox(ram: Memory) -> None:
    band = layer(ram)
    x, y = fox_spot(ram, band)
    pyxel.clip(0, BAND_TOPS[band], SCREEN_WIDTH, BAND_HEIGHT)
    if ram[at.MODE] == LOST and ram[at.DEATH] == SPIKED:
        if ram[at.FRAME] // 3 % 2:
            tinted("Vesper falling", x, y, ROSE)
        pyxel.clip()
        return
    if ram[at.COMBO] >= MOST_COMBO and ram[at.MODE] != LOST:
        pyxel.dither(0.4)
        for step in (2, 1):
            tinted(pose(ram), x - step * TRAIL_GAP, y, SUN if band == 0 else MOON)
        pyxel.dither(1.0)
    sprite(pose(ram), x, y)
    if ram[at.STUMBLING]:
        dazed(x, y, ram[at.FRAME])
    pyxel.clip()


def draw_magpie(ram: Memory) -> None:
    band = ram[at.MAGPIE_LAYER] % 2
    x = magpie_px(ram) - camera(ram)
    top = BAND_TOPS[band]
    bob = MAGPIE_BOB * pyxel.sin(ram[at.FRAME] * 6) // 2
    name = "Magpie wings up" if ram[at.FRAME] // FLAP_EVERY % 2 else "Magpie wings down"
    pyxel.clip(0, top, SCREEN_WIDTH, BAND_HEIGHT)
    if x < SCREEN_WIDTH:
        if band == MIDNIGHT:
            pyxel.pal(NIGHT, STONE)
        sprite(name, x, top + FLIGHT_Y + int(bob))
        pyxel.pal()
    else:
        tip = SCREEN_WIDTH - 2
        pyxel.tri(
            tip, top + FLIGHT_Y + 5, tip - ARROW_SIZE, top + FLIGHT_Y, tip - ARROW_SIZE, top + FLIGHT_Y + 10, NIGHT
        )
    pyxel.clip()


def draw_particle(ram: Memory, slot: int) -> None:
    base = at.PARTICLES + slot * at.PARTICLE_SIZE
    life, particle = ram[base + at.PARTICLE_LIFE], ram[base + at.PARTICLE_KIND]
    x, y = ram[base + at.PARTICLE_X], ram[base + at.PARTICLE_Y]
    if particle == CONFETTI:
        pyxel.rect(x, y, 2, 2, CONFETTI_COLORS[(slot + life // 3) % len(CONFETTI_COLORS)])
    elif particle in (SPARK, STAR):
        pyxel.pset(x, y, SUN if life % 4 < 2 else CREAM)
    elif particle == FEATHER:
        pyxel.line(x, y, x + 2, y + life % 2, CREAM if slot % 2 else NIGHT)
    elif particle in PARTICLE_COLORS:
        pyxel.rect(x, y, 2, 2, PARTICLE_COLORS[particle])


def draw_particles(ram: Memory) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        if ram[at.PARTICLES + slot * at.PARTICLE_SIZE + at.PARTICLE_LIFE]:
            draw_particle(ram, slot)
