from collections.abc import Callable

from retrospeedlab.games.floeporter import cartridge
from retrospeedlab.games.floeporter.codes import PLAY
from retrospeedlab.games.floeporter.layout import LOCK, MODE, MOVES
from retrospeedlab.games.floeporter.stage import current_room
from retrospeedlab.games.shared.pad import buttons_of
from tests.games.floeporter.solver import by_frames, solve

Done = Callable[[bytearray], bool]
NAMES = ("UP", "DOWN", "LEFT", "RIGHT")
MOVE_WAIT = 200


def walk(ram: bytearray, directions: tuple[int, ...] | list[int]) -> list[str]:
    presses: list[str] = []
    for direction in directions:
        moves = ram[MOVES]
        for _ in range(MOVE_WAIT):
            cartridge.step(ram, buttons_of(NAMES[direction]))
            presses.append(NAMES[direction])
            if ram[MOVES] != moves:
                break
        else:
            raise RuntimeError(f"The porter never moved {NAMES[direction]}")
    return presses


def ready(ram: bytearray) -> bool:
    return ram[MODE] == PLAY and not ram[LOCK] and not ram[MOVES]


def fly(ram: bytearray, done: Done, limit: int) -> list[str]:
    presses: list[str] = []
    while len(presses) < limit and not done(ram):
        if not ready(ram):
            cartridge.step(ram, buttons_of(""))
            presses.append("")
            continue
        plan = solve(current_room(ram), by_frames)
        if plan is None:
            raise RuntimeError("A room has no solution")
        presses += walk(ram, plan)
    return presses
