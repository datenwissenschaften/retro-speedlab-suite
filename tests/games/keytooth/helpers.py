from collections.abc import Callable, Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.keytooth import cartridge
from retrospeedlab.games.keytooth.body import place
from retrospeedlab.games.keytooth.codes import PLAY
from retrospeedlab.games.keytooth.foes import WAKE_FRAMES, clear_foes
from retrospeedlab.games.keytooth.layout import DEPTH, MODE, TEETH
from retrospeedlab.games.keytooth.rooms import begin_floor, enter_room
from retrospeedlab.games.keytooth.stage import floor_plan
from retrospeedlab.games.keytooth.tine import hero_body
from retrospeedlab.games.keytooth.tuning import TILE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "keytooth" / "full.route"
START_LIMIT = 1000
HALF_TILE = TILE // 2


def powered_on(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    buttons = buttons_of(names)
    for _ in range(frames):
        cartridge.step(ram, buttons)


def until(ram: bytearray, names: str, done: Callable[[bytearray], bool], limit: int) -> None:
    for _ in range(limit):
        if done(ram):
            return
        press(ram, names, 1)
    raise AssertionError(f"Holding {names!r} for {limit} frames never got there")


def skip_story(ram: bytearray) -> None:
    press(ram, "START", 1)
    press(ram, "A", 1)


def playing() -> bytearray:
    ram = powered_on(False)
    skip_story(ram)
    until(ram, "", lambda now: now[MODE] == PLAY, START_LIMIT)
    return ram


def on_floor(floor: int, teeth: int) -> bytearray:
    ram = playing()
    ram[DEPTH], ram[TEETH] = floor, teeth
    begin_floor(ram)
    return ram


def in_room(floor: int, room: int, tile: tuple[int, int], teeth: int) -> bytearray:
    ram = on_floor(floor, teeth)
    enter_room(ram, floor_plan(ram), room)
    put_hero(ram, tile)
    return ram


def put_hero(ram: bytearray, tile: tuple[int, int]) -> None:
    place(ram, hero_body(ram, floor_plan(ram)), tile[0] * TILE + HALF_TILE, tile[1] * TILE + HALF_TILE)


def emptied(ram: bytearray) -> bytearray:
    clear_foes(ram)
    return ram


def awake_all(ram: bytearray) -> None:
    press(ram, "", WAKE_FRAMES + 1)


def replay(path: Path, unlocked: bool) -> Iterator[bytes]:
    ram = powered_on(unlocked)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN, False))
