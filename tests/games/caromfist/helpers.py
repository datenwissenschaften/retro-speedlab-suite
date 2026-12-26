from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.caromfist import cartridge
from retrospeedlab.games.caromfist.codes import PLAY
from retrospeedlab.games.caromfist.layout import ENGAGED, MODE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "caromfist" / "full.route"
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
    raise RuntimeError("The district never came into play")


def playing() -> bytearray:
    ram = booted(False)
    press(ram, "START", 1)
    press(ram, "A", 1)
    return until_play(ram)


def engaged() -> bytearray:
    ram = playing()
    for _ in range(START_LIMIT):
        if ram[ENGAGED]:
            return ram
        press(ram, "RIGHT", 1)
    raise RuntimeError("The first arena lock never closed")


def replay(path: Path, unlocked: bool) -> Iterator[bytes]:
    ram = booted(unlocked)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


# The route runs on into the outro; the campaign run ends on the frame it is won.
@cache
def full_run() -> tuple[bytes, ...]:
    frames = tuple(replay(FULL_RUN, False))
    return frames[: next(index for index, ram in enumerate(frames) if cartridge.won(ram)) + 1]
