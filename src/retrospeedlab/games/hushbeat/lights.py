import pyxel

from retrospeedlab.games.hushbeat.codes import EAST, WEST
from retrospeedlab.games.hushbeat.draw import cell_origin, faded, solid
from retrospeedlab.games.hushbeat.grid import Beam, Watchers, neighbor
from retrospeedlab.games.hushbeat.palette import BONE, GOLD, NIGHT, ORANGE, PINK, RED, SLATE
from retrospeedlab.games.hushbeat.tuning import COLUMNS, TILE
from retrospeedlab.games.hushbeat.watch import Watch, pool

HALF = TILE // 2
CONE_BASE = 6
CONE_STEP = 2
CONE_ALPHA = 0.55
CONE_FADE = 0.08
FLASH_BOOST = 0.2
POOL_ALPHA = 0.35
SPOT_RADIUS = 10
SPOT_REACH = 13
EMITTER = 4
BAND = 2
DOT_EVERY = 4


def boost(flash: bool) -> float:
    return FLASH_BOOST if flash else 0.0


def draw_cone(cells: tuple[int, ...], origin: int, flash: bool) -> None:
    horizontal = cells[0] // COLUMNS == origin // COLUMNS
    for distance, cell in enumerate(cells, start=1):
        x, y = cell_origin(cell)
        inset = max(0, CONE_BASE - distance * CONE_STEP)
        faded(CONE_ALPHA - distance * CONE_FADE + boost(flash))
        if horizontal:
            pyxel.rect(x, y + inset, TILE, TILE - 2 * inset, GOLD)
        else:
            pyxel.rect(x + inset, y, TILE - 2 * inset, TILE, GOLD)
    solid()


def draw_rays(watch: Watch, flash: bool) -> None:
    for origin, cells in zip(watch.origins, watch.rays):
        if cells:
            draw_cone(cells, origin, flash)


def draw_pools(watch: Watch, flash: bool) -> None:
    for center, reach in watch.lamps:
        faded(POOL_ALPHA + boost(flash))
        for cell in pool(center, reach):
            x, y = cell_origin(cell)
            pyxel.rect(x, y, TILE, TILE, GOLD)
        x, y = cell_origin(center)
        faded(0.5)
        pyxel.circ(x + HALF, y + HALF, SPOT_RADIUS, BONE)
        solid()
        pyxel.circb(x + HALF, y + HALF, SPOT_RADIUS + reach * SPOT_REACH, ORANGE)


def draw_emitters(cast: Watchers, now: Watch) -> None:
    for beam in cast.beams:
        lit = beam.cells in now.beams
        for end, step in ((beam.cells[0], beam.direction ^ 1), (beam.cells[-1], beam.direction)):
            tip = neighbor(end, step)
            if tip is None:
                continue
            x, y = cell_origin(tip)
            pyxel.rect(x + HALF - EMITTER, y + HALF - EMITTER, EMITTER * 2, EMITTER * 2, SLATE)
            pyxel.rectb(x + HALF - EMITTER, y + HALF - EMITTER, EMITTER * 2, EMITTER * 2, NIGHT)
            pyxel.rect(x + HALF - 1, y + HALF - 1, 2, 2, RED if lit else NIGHT)


def draw_beam(beam: Beam, core: int) -> None:
    for cell in beam.cells:
        x, y = cell_origin(cell)
        if beam.direction in (EAST, WEST):
            pyxel.rect(x, y + HALF - BAND, TILE, BAND * 2, RED)
            pyxel.line(x, y + HALF, x + TILE - 1, y + HALF, core)
        else:
            pyxel.rect(x + HALF - BAND, y, BAND * 2, TILE, RED)
            pyxel.line(x + HALF, y, x + HALF, y + TILE - 1, core)


def draw_warning(beam: Beam) -> None:
    for cell in beam.cells:
        x, y = cell_origin(cell)
        for offset in range(0, TILE, DOT_EVERY):
            if beam.direction in (EAST, WEST):
                pyxel.pset(x + offset, y + HALF, RED)
            else:
                pyxel.pset(x + HALF, y + offset, RED)


def draw_lasers(cast: Watchers, now: Watch, soon: Watch, frame: int) -> None:
    for beam in cast.beams:
        if beam.cells in now.beams:
            draw_beam(beam, PINK if frame % 4 < 2 else BONE)
        elif beam.cells in soon.beams:
            draw_warning(beam)
    draw_emitters(cast, now)
