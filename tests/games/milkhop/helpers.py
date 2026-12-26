from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.milkhop import cartridge
from retrospeedlab.games.milkhop.codes import CANAL, PLAY
from retrospeedlab.games.milkhop.girl import place_girl
from retrospeedlab.games.milkhop.layout import MODE
from retrospeedlab.games.milkhop.stage import current_district
from retrospeedlab.games.milkhop.traffic import footing
from retrospeedlab.games.milkhop.tuning import RIGHT_EDGE, SUBPIXELS, TILE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "milkhop" / "full.route"
NOTHING = buttons_of("")
START_LIMIT = 1000
MARGIN = (-4, 0, 4)


def booted(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    buttons = buttons_of(names)
    for _ in range(frames):
        cartridge.step(ram, buttons)


def tap(ram: bytearray, names: str) -> None:
    press(ram, names, 1)
    press(ram, "", 1)


def until_play(ram: bytearray) -> bytearray:
    for _ in range(START_LIMIT):
        if ram[MODE] == PLAY:
            return ram
        cartridge.step(ram, NOTHING)
    raise RuntimeError("The district never started")


def playing() -> bytearray:
    ram = booted(False)
    press(ram, "START", 1)
    press(ram, "A", 1)
    return until_play(ram)


def replay(path: Path, unlocked: bool) -> Iterator[bytes]:
    ram = booted(unlocked)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN, False))


def open_water(ram: bytearray) -> tuple[int, int]:
    district = current_district(ram)
    for row, lane in enumerate(district.lanes):
        if lane.kind != CANAL:
            continue
        for x in range(TILE, RIGHT_EDGE, TILE):
            if not any(footing(ram, district, row, x + shift) for shift in MARGIN):
                return x, row
    raise RuntimeError("The street has no open water")


def sink(ram: bytearray) -> None:
    until_play(ram)
    x, row = open_water(ram)
    place_girl(ram, x * SUBPIXELS, row)
    cartridge.step(ram, NOTHING)
