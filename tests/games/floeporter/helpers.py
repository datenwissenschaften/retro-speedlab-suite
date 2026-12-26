from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.floeporter import cartridge
from retrospeedlab.games.floeporter.codes import PLAY
from retrospeedlab.games.floeporter.layout import LOCK, MODE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "floeporter" / "full.route"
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
        if ram[MODE] == PLAY and not ram[LOCK]:
            return ram
        cartridge.step(ram, NOTHING)
    raise RuntimeError("The porter never got to move")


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
