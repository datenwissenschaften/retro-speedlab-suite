from collections.abc import Callable
from dataclasses import dataclass

from retrospeedlab.games.duskstep import cartridge
from retrospeedlab.games.duskstep.codes import DROP, LOST
from retrospeedlab.games.duskstep.fox import fox_px, fox_py, fox_x, layer
from retrospeedlab.games.duskstep.layout import COMBO, FOX_VY, GROUNDED, MODE, STUMBLING
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import Memory, signed_word
from retrospeedlab.games.speedrun.duskstep import ACTIONS

MOVES = tuple(presses for name, presses in ACTIONS.items() if name != "start")
BUTTONS = {names: buttons_of(names) for presses in MOVES for names in presses}
COMBO_WORTH = 64
CELL = 2
FALLING = 16


@dataclass(slots=True, frozen=True)
class Trail:
    parent: "Trail | None"
    presses: tuple[str, ...]


def unwind(trail: Trail | None) -> list[str]:
    parts: list[tuple[str, ...]] = []
    while trail is not None:
        parts.append(trail.presses)
        trail = trail.parent
    return [names for part in reversed(parts) for names in part]


def key(ram: Memory) -> tuple[int, ...]:
    velocity = signed_word(ram, FOX_VY) // FALLING
    return fox_px(ram) // CELL, fox_py(ram) // CELL, layer(ram), ram[COMBO], ram[GROUNDED], velocity, ram[STUMBLING]


def score(ram: Memory) -> int:
    return fox_x(ram) + ram[COMBO] * COMBO_WORTH


def failed(ram: Memory) -> bool:
    return ram[MODE] in (LOST, DROP)


def run_until(ram: bytearray, goal: Callable[[Memory], bool], steps: int, beam: int) -> list[str] | None:
    frontier: list[tuple[bytes, Trail | None]] = [(bytes(ram), None)]
    for _ in range(steps):
        found: dict[tuple[int, ...], tuple[int, bytes, Trail]] = {}
        for state, trail in frontier:
            for presses in MOVES:
                child = bytearray(state)
                for frame, names in enumerate(presses):
                    cartridge.step(child, BUTTONS[names])
                    if failed(child):
                        break
                    if goal(child):
                        ram[:] = child
                        return unwind(trail) + list(presses[: frame + 1])
                else:
                    spot, worth = key(child), score(child)
                    if spot not in found or found[spot][0] < worth:
                        found[spot] = (worth, bytes(child), Trail(trail, presses))
        ranked = sorted(found.values(), key=lambda entry: entry[0], reverse=True)[:beam]
        frontier = [(state, trail) for _, state, trail in ranked]
        if not frontier:
            return None
    return None
