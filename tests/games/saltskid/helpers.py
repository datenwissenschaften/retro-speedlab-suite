from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.saltskid import cartridge
from retrospeedlab.games.saltskid.codes import COUNTDOWN, INTRO, RACE
from retrospeedlab.games.saltskid.flow import begin_course
from retrospeedlab.games.saltskid.geometry import beside, heading
from retrospeedlab.games.saltskid.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, LEVEL, MODE
from retrospeedlab.games.saltskid.skiff import load_skiff, store_skiff
from retrospeedlab.games.saltskid.stage import track_now
from retrospeedlab.games.saltskid.tuning import NODE_UNITS, SUBPIXELS
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "saltskid" / "full.route"
NOTHING = buttons_of("")
CENTRE = SUBPIXELS // 2


def powered_on(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    buttons = buttons_of(names)
    for _ in range(frames):
        cartridge.step(ram, buttons)


def skip_story(ram: bytearray) -> None:
    press(ram, "START", 1)
    press(ram, "A", 1)


def until(ram: bytearray, mode: int) -> bytearray:
    while ram[MODE] != mode:
        if ram[MODE] not in (INTRO, COUNTDOWN, mode):
            raise RuntimeError(f"Waited for mode {mode}, reached {ram[MODE]}")
        cartridge.step(ram, NOTHING)
    return ram


def racing(level: int) -> bytearray:
    ram = powered_on(False)
    skip_story(ram)
    ram[LEVEL] = level
    return until(ram, RACE)


def endless_race(seed: int, number: int) -> bytearray:
    ram = powered_on(True)
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, seed)
    set_word(ram, ENDLESS_CLEARED, number)
    begin_course(ram)
    return ram


def cruising(level: int, at: int, side: int, speed: int) -> bytearray:
    ram = racing(level)
    track = track_now(ram)
    skiff = load_skiff(ram)
    x, y = beside(track, at, side)
    skiff.x, skiff.y = x * SUBPIXELS + CENTRE, y * SUBPIXELS + CENTRE
    skiff.heading = skiff.travel = heading(track, at)
    skiff.speed, skiff.node, skiff.progress = speed, at, at * NODE_UNITS
    store_skiff(ram, skiff)
    return ram


def replay(path: Path) -> Iterator[bytes]:
    ram = powered_on(False)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN))
