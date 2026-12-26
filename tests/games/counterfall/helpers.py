from collections.abc import Iterator
from pathlib import Path

from retrospeedlab.games.counterfall import cartridge
from retrospeedlab.games.counterfall.codes import PLAY
from retrospeedlab.games.counterfall.layout import MODE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "counterfall" / "full.route"
INTRO_LIMIT = 400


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


def playing() -> bytearray:
    ram = powered_on()
    skip_story(ram)
    for _ in range(INTRO_LIMIT):
        if ram[MODE] == PLAY:
            return ram
        press(ram, "", 1)
    raise RuntimeError("The first room never started")


def replay(path: Path) -> Iterator[bytes]:
    ram = powered_on()
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


def final_ram(path: Path) -> bytes:
    *_, last = replay(path)
    return last
