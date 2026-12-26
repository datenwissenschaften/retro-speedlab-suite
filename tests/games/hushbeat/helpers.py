from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.hushbeat import cartridge
from retrospeedlab.games.hushbeat.clock import reset_clock
from retrospeedlab.games.hushbeat.codes import PLAY
from retrospeedlab.games.hushbeat.layout import BEAT_LENGTH, BEAT_PHASE, HEIST, MODE
from retrospeedlab.games.hushbeat.rooms import begin_play, enter_room
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "hushbeat" / "full.route"
NOTHING = buttons_of("")
START_LIMIT = 1000


def powered_on() -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    buttons = buttons_of(names)
    for _ in range(frames):
        cartridge.step(ram, buttons)


def playing() -> bytearray:
    ram = powered_on()
    press(ram, "START", 1)
    press(ram, "A", 1)
    for _ in range(START_LIMIT):
        if ram[MODE] == PLAY:
            return ram
        cartridge.step(ram, NOTHING)
    raise RuntimeError("The first room never started")


def entered(heist: int, room: int) -> bytearray:
    ram = playing()
    ram[HEIST] = heist
    enter_room(ram, room)
    reset_clock(ram)
    begin_play(ram)
    return ram


def to_beat(ram: bytearray) -> None:
    while ram[BEAT_PHASE] + 1 != ram[BEAT_LENGTH]:
        cartridge.step(ram, NOTHING)


def on_beat(ram: bytearray, names: str) -> None:
    to_beat(ram)
    press(ram, names, 1)


def replay(path: Path) -> Iterator[bytes]:
    ram = powered_on()
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN))
