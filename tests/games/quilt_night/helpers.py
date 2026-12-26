from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.quilt_night import cartridge
from retrospeedlab.games.quilt_night.codes import PLAY
from retrospeedlab.games.quilt_night.layout import CLEARED, ENDLESS, LEVEL, MODE, RUN_SEED
from retrospeedlab.games.quilt_night.transitions import begin_quilt
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "quilt_night" / "full.route"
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


def until_play(ram: bytearray) -> bytearray:
    for _ in range(START_LIMIT):
        if ram[MODE] == PLAY:
            return ram
        cartridge.step(ram, NOTHING)
    raise RuntimeError("The quilt never started")


def playing(level: int) -> bytearray:
    ram = booted(False)
    press(ram, "START", 1)
    ram[LEVEL] = level
    begin_quilt(ram)
    return until_play(ram)


def endless_quilt_at(seed: int, number: int) -> bytearray:
    ram = booted(True)
    press(ram, "", 30)
    press(ram, "SELECT", 1)
    set_word(ram, RUN_SEED, seed)
    set_word(ram, CLEARED, number)
    ram[ENDLESS] = 1
    begin_quilt(ram)
    return until_play(ram)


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
