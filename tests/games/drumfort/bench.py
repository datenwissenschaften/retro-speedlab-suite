from collections.abc import Iterator
from pathlib import Path

from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.games.drumfort import cartridge
from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.codes import INTRO
from retrospeedlab.games.drumfort.roster import spawn_foe
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

COLLECTION = GAMES_COLLECTION
FULL_RUN = RUNS / "drumfort" / "full.route"


def powered_on() -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    buttons = buttons_of(names)
    for _ in range(frames):
        cartridge.step(ram, buttons)


def tap(ram: bytearray, names: str) -> None:
    press(ram, names, 1)
    press(ram, "", 1)


def started() -> bytearray:
    ram = powered_on()
    press(ram, "START", 1)
    press(ram, "A", 1)
    while ram[at.MODE] == INTRO:
        press(ram, "", 1)
    return ram


def replay(path: Path) -> Iterator[bytes]:
    ram = powered_on()
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


def replayed(path: Path, frames: int) -> bytearray:
    ram = powered_on()
    for index, buttons in enumerate(route_frames(load_route(path))):
        if index == frames:
            break
        cartridge.step(ram, buttons)
    return ram


def lone_foe(ram: bytearray, kind: int, lane: int, x: int) -> int:
    spawn_foe(ram, kind, lane, x)
    return next(base for base in range(at.FOES, at.FOES + at.FOE_SLOTS * at.FOE_SIZE, at.FOE_SIZE) if ram[base])
