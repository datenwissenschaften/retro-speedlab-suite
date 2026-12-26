from collections.abc import Iterator
from pathlib import Path

from retrospeedlab.games.comet_courier import cartridge
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "comet_courier" / "full.route"
STAGE_ONE_RUN = RUNS / "comet_courier" / "stage1.route"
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


def replay(path: Path) -> Iterator[bytes]:
    ram = powered_on()
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)
