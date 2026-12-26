from collections.abc import Iterator
from pathlib import Path

from retrospeedlab.games.cinderhook import cartridge
from retrospeedlab.games.cinderhook.checkpoints import begin_stage
from retrospeedlab.games.cinderhook.codes import PLAY
from retrospeedlab.games.cinderhook.layout import MODE, STAGE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "cinderhook" / "full.route"
INTRO_LIMIT = 400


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
    for _ in range(INTRO_LIMIT):
        if ram[MODE] == PLAY:
            return ram
        press(ram, "", 1)
    raise RuntimeError("The first stage never started")


def staged(stage: int) -> bytearray:
    ram = playing()
    ram[STAGE] = stage
    begin_stage(ram)
    return ram


def replay(path: Path) -> Iterator[bytes]:
    ram = powered_on()
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


def final_ram(path: Path) -> bytes:
    *_, last = replay(path)
    return last
