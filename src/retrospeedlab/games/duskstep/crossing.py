import pyxel

from retrospeedlab.games.duskstep.bandview import backdrop
from retrospeedlab.games.duskstep.cast import SOCKS
from retrospeedlab.games.duskstep.chase import thief
from retrospeedlab.games.duskstep.codes import LAYERS, MIDNIGHT, NOON
from retrospeedlab.games.duskstep.draw import sprite, tile, tinted
from retrospeedlab.games.duskstep.palette import INK, MOON, NIGHT
from retrospeedlab.games.duskstep.street import FLOOR_ROW
from retrospeedlab.games.duskstep.tuning import BAND_TOPS, TILE

SPLIT_LIFT, STEPS = 20, ((64, 104), (140, 176))
RUNNER_X = 80


def street_band(band: int, clock: int) -> None:
    top = BAND_TOPS[band]
    backdrop(band, clock * 3, clock)
    for x in range(-(clock * 3 % TILE), pyxel.width, TILE):
        tile("Rooftop", x, top + FLOOR_ROW * TILE, band == MIDNIGHT)


def runner_band(clock: int) -> int:
    return MIDNIGHT if any(start <= clock < end for start, end in STEPS) else NOON


def split(clock: int) -> None:
    pyxel.cls(INK)
    pyxel.camera(0, SPLIT_LIFT)
    for band in LAYERS:
        street_band(band, clock)
    name = SOCKS[clock // 4 % 2]
    lead = runner_band(clock)
    for band in LAYERS:
        y = BAND_TOPS[band] + FLOOR_ROW * TILE - 16
        if band == lead:
            sprite(name, RUNNER_X, y)
            continue
        pyxel.dither(0.5)
        tinted(name, RUNNER_X, y, MOON if band == MIDNIGHT else NIGHT)
        pyxel.dither(1.0)
    thief(196 + round(pyxel.sin(clock * 3) * 10), BAND_TOPS[MIDNIGHT] + 24, clock, "Parcel")
    pyxel.camera()
