from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.sluicewell import cartridge
from retrospeedlab.games.sluicewell.codes import FALLING, PLAY
from retrospeedlab.games.sluicewell.layout import ACTIVE, MODE
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "sluicewell" / "full.route"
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


def wait_for_stone(ram: bytearray) -> bytearray:
    for _ in range(START_LIMIT):
        if ram[MODE] == PLAY and ram[ACTIVE] == FALLING:
            return ram
        cartridge.step(ram, NOTHING)
    raise RuntimeError("No stone became controllable")


def skip_story(ram: bytearray) -> None:
    press(ram, "START", 1)
    press(ram, "A", 1)


def playing() -> bytearray:
    ram = booted(False)
    skip_story(ram)
    return wait_for_stone(ram)


def tap(ram: bytearray, names: str) -> None:
    press(ram, names, 1)
    press(ram, "", 1)


def replay(path: Path, unlocked: bool) -> Iterator[bytes]:
    ram = booted(unlocked)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN, False))
