from collections.abc import Callable, Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.goose_joust import cartridge
from retrospeedlab.games.goose_joust.codes import PLAY
from retrospeedlab.games.goose_joust.flow import begin_arena
from retrospeedlab.games.goose_joust.layout import ARENA, MODE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "goose_joust" / "full.route"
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


def until(ram: bytearray, names: str, done: Callable[[bytearray], bool], limit: int) -> bytearray:
    for _ in range(limit):
        if done(ram):
            return ram
        press(ram, names, 1)
    raise AssertionError(f"Holding {names!r} for {limit} frames never got there")


def until_play(ram: bytearray) -> bytearray:
    return until(ram, "", lambda now: now[MODE] == PLAY, START_LIMIT)


def playing() -> bytearray:
    ram = booted(False)
    press(ram, "START", 1)
    press(ram, "A", 1)
    return until_play(ram)


def in_arena(number: int) -> bytearray:
    ram = playing()
    ram[ARENA] = number
    begin_arena(ram)
    return ram


def replay(path: Path, unlocked: bool) -> Iterator[bytes]:
    ram = booted(unlocked)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN, False))
