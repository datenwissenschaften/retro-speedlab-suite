from collections.abc import Iterator
from pathlib import Path

from retrospeedlab.games.deepset import cartridge
from retrospeedlab.games.deepset.body import place_hero
from retrospeedlab.games.deepset.codes import PLAY
from retrospeedlab.games.deepset.layout import DEPTH, GROUNDED, HERO_VY, MODE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "deepset" / "full.route"
INTRO_LIMIT = 400


def powered_on(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    buttons = buttons_of(names)
    for _ in range(frames):
        cartridge.step(ram, buttons)


def wait_for(ram: bytearray, mode: int) -> None:
    for _ in range(INTRO_LIMIT):
        if ram[MODE] == mode:
            return
        press(ram, "", 1)
    raise RuntimeError(f"Mode {mode} never came")


def playing_depth(depth: int) -> bytearray:
    ram = powered_on(False)
    press(ram, "START", 1)
    press(ram, "A", 1)
    ram[DEPTH] = depth
    wait_for(ram, PLAY)
    return ram


def dropped(depth: int, x: int, y: int) -> bytearray:
    ram = playing_depth(depth)
    place_hero(ram, x, y)
    set_word(ram, HERO_VY, 0)
    ram[GROUNDED] = 0
    return ram


def replay(path: Path, unlocked: bool) -> Iterator[bytes]:
    ram = powered_on(unlocked)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


def final_ram(path: Path) -> bytes:
    *_, last = replay(path, False)
    return last
