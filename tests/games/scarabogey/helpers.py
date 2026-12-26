from collections.abc import Iterator
from functools import cache
from pathlib import Path

from retrospeedlab.games.scarabogey import cartridge
from retrospeedlab.games.scarabogey.ball import load_ball, resting, store_ball
from retrospeedlab.games.scarabogey.codes import AIM
from retrospeedlab.games.scarabogey.layout import GARDEN, HOLE, LIE_X, LIE_Y, MODE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_triple
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

FULL_RUN = RUNS / "scarabogey" / "full.route"
NOTHING = buttons_of("")
SETTLE_LIMIT = 60 * 30


def powered_on(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    buttons = buttons_of(names)
    for _ in range(frames):
        cartridge.step(ram, buttons)


def until(ram: bytearray, mode: int) -> bytearray:
    for _ in range(SETTLE_LIMIT):
        if ram[MODE] == mode:
            return ram
        cartridge.step(ram, NOTHING)
    raise RuntimeError(f"Waited for mode {mode}, stuck in {ram[MODE]}")


def skip_story(ram: bytearray) -> None:
    press(ram, "START", 1)
    press(ram, "A", 1)


def teed(garden: int, hole: int) -> bytearray:
    ram = powered_on(False)
    skip_story(ram)
    ram[GARDEN], ram[HOLE] = garden, hole
    return until(ram, AIM)


def placed(garden: int, hole: int, x: int, y: int, vx: int, vy: int) -> bytearray:
    ram = teed(garden, hole)
    ball = resting(x, y)
    ball.vx, ball.vy = vx, vy
    store_ball(ram, ball)
    set_triple(ram, LIE_X, x)
    set_triple(ram, LIE_Y, y)
    return ram


def ball_of(ram: bytearray) -> tuple[int, int]:
    ball = load_ball(ram)
    return ball.px, ball.py


def replay(path: Path) -> Iterator[bytes]:
    ram = powered_on(False)
    for buttons in route_frames(load_route(path)):
        cartridge.step(ram, buttons)
        yield bytes(ram)


@cache
def full_run() -> tuple[bytes, ...]:
    return tuple(replay(FULL_RUN))
