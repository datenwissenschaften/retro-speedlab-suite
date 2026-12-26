from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_triple
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames
from retrospeedlab.games.sumspire import cartridge
from retrospeedlab.games.sumspire.codes import INTRO, PLAY
from retrospeedlab.games.sumspire.layout import FLOOR, FLOOR_POWER, LEVEL, MODE
from retrospeedlab.games.sumspire.world import enter_floor

FULL_RUN = RUNS / "sumspire" / "full.route"
NOTHING = buttons_of("")


def powered_on() -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    buttons = buttons_of(names)
    for _ in range(frames):
        cartridge.step(ram, buttons)


def skip_story(ram: bytearray) -> None:
    press(ram, "START", 1)
    press(ram, "A", 1)


def started() -> bytearray:
    ram = powered_on()
    skip_story(ram)
    while ram[MODE] == INTRO:
        cartridge.step(ram, NOTHING)
    if ram[MODE] != PLAY:
        raise RuntimeError(f"START led to mode {ram[MODE]}, not play")
    return ram


def on_floor(level: int, floor: int, power: int) -> bytearray:
    ram = started()
    ram[LEVEL], ram[FLOOR] = level, floor
    set_triple(ram, FLOOR_POWER, power)
    enter_floor(ram)
    return ram


def replay(path: Path) -> Iterator[bytes]:
    ram = powered_on()
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN))
