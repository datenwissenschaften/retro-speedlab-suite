from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.fusehop import cartridge
from retrospeedlab.games.fusehop.chambers import Chamber
from retrospeedlab.games.fusehop.codes import PLAY, START
from retrospeedlab.games.fusehop.foes import spawn_foes
from retrospeedlab.games.fusehop.grid import find, foe_spawns, load_chamber
from retrospeedlab.games.fusehop.hero import centered, hero_tile, place_hero
from retrospeedlab.games.fusehop.jars import clear_jars
from retrospeedlab.games.fusehop.layout import MODE
from retrospeedlab.games.fusehop.tuning import COLUMNS
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "fusehop" / "full.route"
NOTHING = buttons_of("")
START_LIMIT = 1000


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
    raise RuntimeError("The chamber never started")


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


def arena(rows: tuple[str, ...]) -> bytearray:
    ram = playing()
    chamber = Chamber(rows, ())
    load_chamber(ram, chamber)
    place_hero(ram, find(ram, START))
    spawn_foes(ram, foe_spawns(chamber))
    clear_jars(ram)
    return ram


def at_tile(ram: bytearray, row: int, column: int) -> bool:
    return centered(ram) and hero_tile(ram) == row * COLUMNS + column
