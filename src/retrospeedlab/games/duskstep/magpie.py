from retrospeedlab.games.duskstep.campaign import TOWER_COLUMNS
from retrospeedlab.games.duskstep.codes import FEATHER, FLIT, FLIT_BANNER
from retrospeedlab.games.duskstep.effects import banner, burst, signal
from retrospeedlab.games.duskstep.fox import camera, fox_px, layer
from retrospeedlab.games.duskstep.layout import MAGPIE_LAYER, MAGPIE_X
from retrospeedlab.games.duskstep.stage import current_route, route_end
from retrospeedlab.games.duskstep.tuning import (
    BAND_TOPS,
    CATCH_RANGE,
    FOX_WIDTH,
    MAGPIE_LEAD,
    MAGPIE_SPEED,
    SEGMENT_WIDTH,
    SUBPIXELS,
    TILE,
)
from retrospeedlab.games.shared.ram import Memory, set_triple, triple

SHIFT = 4
MAGPIE_HALF = TILE // 2
FLIGHT_Y = 2 * TILE


def magpie_px(ram: Memory) -> int:
    return triple(ram, MAGPIE_X) >> SHIFT


def perch(ram: Memory) -> int:
    return route_end(ram) - (TOWER_COLUMNS + 1) * TILE


def magpie_layer_at(ram: Memory, px: int) -> int:
    flight = current_route(ram).magpie
    return flight[min(len(flight) - 1, px // SEGMENT_WIDTH)]


def release_magpie(ram: bytearray, fox: int) -> None:
    set_triple(ram, MAGPIE_X, (fox + MAGPIE_LEAD) * SUBPIXELS)
    ram[MAGPIE_LAYER] = magpie_layer_at(ram, fox + MAGPIE_LEAD)


def magpie_spot(ram: Memory) -> tuple[int, int]:
    return magpie_px(ram) - camera(ram) + MAGPIE_HALF, BAND_TOPS[ram[MAGPIE_LAYER] % 2] + FLIGHT_Y


def fly(ram: bytearray) -> None:
    set_triple(ram, MAGPIE_X, min(perch(ram) * SUBPIXELS, triple(ram, MAGPIE_X) + MAGPIE_SPEED))
    flown = magpie_layer_at(ram, magpie_px(ram))
    if flown == ram[MAGPIE_LAYER]:
        return
    burst(ram, magpie_spot(ram), FEATHER, 8, 2)
    ram[MAGPIE_LAYER] = flown
    burst(ram, magpie_spot(ram), FEATHER, 8, 2)
    signal(ram, FLIT)
    banner(ram, FLIT_BANNER)


def caught(ram: Memory) -> bool:
    gap = fox_px(ram) + FOX_WIDTH // 2 - magpie_px(ram) - MAGPIE_HALF
    return layer(ram) == ram[MAGPIE_LAYER] and abs(gap) < CATCH_RANGE
