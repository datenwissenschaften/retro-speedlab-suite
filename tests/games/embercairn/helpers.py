from collections.abc import Callable, Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.embercairn import cartridge
from retrospeedlab.games.embercairn.codes import PLAY
from retrospeedlab.games.embercairn.layout import MODE, NIGHT
from retrospeedlab.games.embercairn.night import begin_night
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "embercairn" / "full.route"
START_LIMIT = 1000


def powered_on(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    buttons = buttons_of(names)
    for _ in range(frames):
        cartridge.step(ram, buttons)


def until(ram: bytearray, names: str, done: Callable[[bytearray], bool], limit: int) -> None:
    for _ in range(limit):
        if done(ram):
            return
        press(ram, names, 1)
    raise AssertionError(f"Holding {names!r} for {limit} frames never got there")


def skip_story(ram: bytearray) -> None:
    press(ram, "START", 1)
    press(ram, "A", 1)


def playing() -> bytearray:
    ram = powered_on(False)
    skip_story(ram)
    until(ram, "", lambda now: now[MODE] == PLAY, START_LIMIT)
    return ram


def on_night(night: int) -> bytearray:
    ram = playing()
    ram[NIGHT] = night
    begin_night(ram)
    return ram


def replay(path: Path, unlocked: bool) -> Iterator[bytes]:
    ram = powered_on(unlocked)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN, False))
