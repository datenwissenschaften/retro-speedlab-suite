import pyxel

from retrospeedlab.games.hailward.beam import Beam, covers
from retrospeedlab.games.hailward.boats import HALF_WIDTHS, boat_base, boat_x
from retrospeedlab.games.hailward.codes import (
    CHIP,
    DINGHY,
    DROP,
    FOAM,
    GLITTER,
    HAIL,
    HOME_POPUP,
    KNOT,
    SHARD,
    SMACK,
    SNOW,
    SPARK,
    SPLINTER,
    STEAM,
    TRAWLER,
)
from retrospeedlab.games.hailward.draw import centered, glow, sprite, tinted
from retrospeedlab.games.hailward.effects import QUARTER
from retrospeedlab.games.hailward.floes import active_floes, floe_spot
from retrospeedlab.games.hailward.hail import HEALTH, RADII, active_hail, hail_spot
from retrospeedlab.games.hailward.layout import (
    BOAT_FLASH,
    BOAT_KIND,
    BOAT_LANE,
    BOAT_LIT,
    BOAT_SINK,
    BOAT_SLOTS,
    FLOE_FLASH,
    FLOE_HP,
    HAIL_HP,
    HAIL_KIND,
    PARTICLE_KIND,
    PARTICLE_LIFE,
    PARTICLE_SIZE,
    PARTICLE_SLOTS,
    PARTICLE_X,
    PARTICLE_Y,
    PARTICLES,
    POPUP_KIND,
    POPUP_SIZE,
    POPUP_SLOTS,
    POPUP_TIMER,
    POPUP_X,
    POPUP_Y,
    POPUPS,
)
from retrospeedlab.games.hailward.palette import (
    AMBER,
    EMBER,
    GULL,
    ICE,
    INK,
    LAMP,
    MIST,
    RUST,
    SLATE,
    SWELL,
    TIMBER,
)
from retrospeedlab.games.hailward.palette import FOAM as WHITE
from retrospeedlab.games.hailward.sheet import spot
from retrospeedlab.games.hailward.storm import THUNDER_Y
from retrospeedlab.games.hailward.tuning import FLOE_HP as FULL_FLOE_HP
from retrospeedlab.games.hailward.tuning import LANES, SINK_FRAMES
from retrospeedlab.games.shared.ram import Memory, word

SPRITE_NAMES = {HAIL: "Hailstone", CHIP: "Chip", SHARD: "Shard", KNOT: "Hail knot"}
BOAT_NAMES = {DINGHY: "Dinghy", SMACK: "Smack", TRAWLER: "Trawler"}
HOT = {ICE: AMBER, WHITE: LAMP, SLATE: EMBER, MIST: LAMP}
DARK = {WHITE: GULL, EMBER: RUST, AMBER: RUST, MIST: SLATE, LAMP: AMBER}
BLANK = {color: WHITE for color in range(16)}
PARTICLE_COLORS = {STEAM: MIST, DROP: ICE, GLITTER: WHITE, SPARK: AMBER, SPLINTER: TIMBER, FOAM: WHITE, SNOW: WHITE}
TRAILS = {HAIL: 4, CHIP: 2, SHARD: 7, KNOT: 5}
THUNDERHEAD = ((-30, 6, 12), (-14, -4, 18), (6, -8, 20), (26, -2, 16), (40, 6, 10))


def draw_stone(ram: Memory, base: int, beam: Beam, fog: bool, clock: int) -> None:
    kind, (x, y) = ram[base + HAIL_KIND], hail_spot(ram, base)
    lit = covers(beam, x, y, RADII[kind])
    if fog and not lit:
        if (clock + base) % 24 < 2:
            pyxel.pset(x, y, WHITE)
        return
    name = SPRITE_NAMES[kind]
    if kind == HAIL and ram[base + HAIL_HP] * 2 < HEALTH[HAIL]:
        name = "Chip"
    placement = spot(name)
    pyxel.line(x, y - placement.height // 2 - TRAILS[kind], x, y - placement.height // 2 - 1, GULL)
    left, top = x - placement.width // 2, y - placement.height // 2
    if lit:
        glow(x, y, RADII[kind] + 3, AMBER, 0.3)
        tinted(name, left, top, HOT if clock % 4 < 2 else {ICE: LAMP, WHITE: LAMP, SLATE: AMBER})
        return
    sprite(name, left, top)


def draw_hail(ram: Memory, beam: Beam, fog: bool, clock: int) -> None:
    for base in active_hail(ram):
        draw_stone(ram, base, beam, fog, clock)


def boat_swaps(ram: Memory, base: int, clock: int) -> dict[int, int]:
    if ram[base + BOAT_FLASH] % 4 > 1:
        return BLANK
    return {} if ram[base + BOAT_LIT] else DARK


def draw_wake(x: int, lane_y: int, clock: int) -> None:
    for index in range(3):
        offset = (clock // 2 + index * 5) % 15
        pyxel.line(x + offset, lane_y + index % 2, x + offset + 3, lane_y + index % 2, WHITE)


def draw_boat(ram: Memory, base: int, clock: int, fog: bool) -> None:
    kind, lane_y, x = ram[base + BOAT_KIND], LANES[ram[base + BOAT_LANE]], boat_x(ram, base)
    placement = spot(BOAT_NAMES[kind])
    sinking = ram[base + BOAT_SINK]
    drop = (SINK_FRAMES - sinking) // 3 if sinking else 0
    bob = (clock // 16 + base) % 2
    left, top = x - placement.width // 2, lane_y - placement.height + 2 + bob + drop
    lit = ram[base + BOAT_LIT] and not sinking
    if lit:
        glow(x, top + 1, 7, LAMP, 0.25)
        draw_wake(x + HALF_WIDTHS[kind], lane_y, clock)
    if fog and not lit:
        pyxel.circ(left + placement.width // 2, top + 1, 1, AMBER)
        return
    pyxel.clip(0, 0, 256, lane_y + 2)
    tinted(BOAT_NAMES[kind], left, top, boat_swaps(ram, base, clock))
    pyxel.clip()
    pyxel.line(left + 1, lane_y + 2, left + placement.width - 2, lane_y + 2, SWELL)


def draw_lane(ram: Memory, lane: int, clock: int, fog: bool) -> None:
    for slot in range(BOAT_SLOTS):
        base = boat_base(slot)
        if ram[base + BOAT_KIND] and ram[base + BOAT_LANE] == lane:
            draw_boat(ram, base, clock, fog)


def draw_floes(ram: Memory, clock: int) -> None:
    placement = spot("Floe")
    for base in active_floes(ram):
        x, y = floe_spot(ram, base)
        scale = 0.5 + 0.5 * word(ram, base + FLOE_HP) / FULL_FLOE_HP
        swaps = {ICE: AMBER, WHITE: LAMP} if ram[base + FLOE_FLASH] and clock % 4 < 2 else {}
        for old, new in swaps.items():
            pyxel.pal(old, new)
        pyxel.blt(x - placement.width // 2, y - 4, 0, placement.x, 0, placement.width, placement.height, 1, 0, scale)
        pyxel.pal()


def draw_particles(ram: Memory) -> None:
    for slot in range(PARTICLE_SLOTS):
        base = PARTICLES + slot * PARTICLE_SIZE
        life = ram[base + PARTICLE_LIFE]
        if not life:
            continue
        x, y = word(ram, base + PARTICLE_X) // QUARTER, word(ram, base + PARTICLE_Y) // QUARTER
        kind = ram[base + PARTICLE_KIND]
        if kind == STEAM:
            glow(x, y, 1 + (20 - min(20, life)) // 6, MIST, 0.5)
        elif kind == GLITTER and life % 4 < 2:
            pyxel.pset(x, y, LAMP)
        else:
            pyxel.pset(x, y, PARTICLE_COLORS[kind])


def draw_popups(ram: Memory) -> None:
    for slot in range(POPUP_SLOTS):
        base = POPUPS + slot * POPUP_SIZE
        if not ram[base + POPUP_TIMER]:
            continue
        home = ram[base + POPUP_KIND] == HOME_POPUP
        centered(ram[base + POPUP_X], ram[base + POPUP_Y] - 10, "HOME" if home else "SUNK", LAMP if home else EMBER, 1)


def draw_thunderhead(x: int, clock: int, warning: bool) -> None:
    for dx, dy, radius in THUNDERHEAD:
        pyxel.circ(x + dx, THUNDER_Y + dy - 3, radius, GULL)
    for dx, dy, radius in THUNDERHEAD:
        pyxel.circ(x + dx, THUNDER_Y + dy, radius, SLATE)
    for dx, dy, radius in THUNDERHEAD:
        pyxel.circ(x + dx, THUNDER_Y + dy + 4, radius - 2, INK)
    if warning and clock % 6 < 3:
        glow(x, THUNDER_Y + 6, 12, LAMP, 0.5)
        pyxel.line(x - 4, THUNDER_Y + 8, x + 2, THUNDER_Y + 14, LAMP)
