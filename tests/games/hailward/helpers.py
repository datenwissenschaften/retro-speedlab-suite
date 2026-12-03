from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.hailward import cartridge
from retrospeedlab.games.hailward.begin import begin_wave
from retrospeedlab.games.hailward.codes import INTRO, PLAY
from retrospeedlab.games.hailward.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, MODE, WAVE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "hailward" / "full.route"
NOTHING = buttons_of("")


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
    while ram[MODE] == INTRO:
        cartridge.step(ram, NOTHING)
    if ram[MODE] != PLAY:
        raise RuntimeError(f"Expected the night to start, reached mode {ram[MODE]}")
    return ram


def playing(wave: int) -> bytearray:
    ram = booted(False)
    press(ram, "START", 1)
    ram[WAVE] = wave
    begin_wave(ram)
    return until_play(ram)


def endless_at(seed: int, number: int) -> bytearray:
    ram = booted(True)
    press(ram, "SELECT", 1)
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, seed)
    set_word(ram, ENDLESS_CLEARED, number)
    begin_wave(ram)
    return until_play(ram)


def replay(path: Path, unlocked: bool) -> Iterator[bytes]:
    ram = booted(unlocked)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN, False))
