from dataclasses import dataclass
from importlib import import_module
from pathlib import Path

import numpy as np
import typer
from loguru import logger
from numpy.typing import NDArray

from retrospeedlab.arcade.console import cartridge
from retrospeedlab.engine.cartridge import Cartridge
from retrospeedlab.engine.route import Route
from retrospeedlab.games.shared.pad import BUTTON_NAMES
from retrospeedlab.games.speedrun.common import CartridgeRam
from retrospeedlab.games.speedrun.routes import compressed, format_route, load_route, route_frames

LEVEL_WEIGHT = 100_000
LIFE_WEIGHT = 400
CELL_PIXELS = 4
LOWEST = 255
REPORT_EVERY = 25

app = typer.Typer()


@dataclass(slots=True)
class Candidate:
    ram: bytearray
    presses: list[str]
    score: int
    cleared: bool


def press_names(buttons: NDArray[np.int8]) -> str:
    return "+".join(name for name, held in zip(BUTTON_NAMES, buttons) if held and name is not None)


def cell(state: CartridgeRam) -> tuple[object, ...]:
    position = state.position()
    if position is None:
        return (state.level(), state.progress())
    return (state.level(), position.x // CELL_PIXELS, position.y // CELL_PIXELS, state.dynamics())


@dataclass(slots=True, frozen=True)
class BeamSearch:
    module: Cartridge
    info: type[CartridgeRam]
    table: NDArray[np.int8]
    beam: int
    steps: int
    height_weight: int

    def score(self, state: CartridgeRam, level: int) -> int:
        position = state.position()
        height = 0 if position is None else (LOWEST - min(LOWEST, position.y)) * self.height_weight
        lives = state.remaining_lives() or 0
        return ((state.level() or 0) - level) * LEVEL_WEIGHT + state.progress() + height + lives * LIFE_WEIGHT

    def advance(self, parent: Candidate, action: NDArray[np.int8], level: int) -> Candidate | None:
        ram, presses = bytearray(parent.ram), list(parent.presses)
        for buttons in action:
            self.module.step(ram, tuple(bool(button) for button in buttons))
            presses.append(press_names(buttons))
            state = self.info.from_ram(ram)
            if state.failed():
                return None
            if state.finished() or (state.level() or 0) > level:
                return Candidate(ram, presses, 0, True)
        return Candidate(ram, presses, self.score(self.info.from_ram(ram), level), False)

    def expand(self, frontier: list[Candidate], level: int) -> dict[tuple[object, ...], Candidate] | Candidate:
        found: dict[tuple[object, ...], Candidate] = {}
        for parent in frontier:
            for action in self.table:
                child = self.advance(parent, action, level)
                if child is None:
                    continue
                if child.cleared:
                    return child
                key = cell(self.info.from_ram(child.ram))
                if key not in found or found[key].score < child.score:
                    found[key] = child
        return found

    def run(self, start: bytearray) -> list[str]:
        level = self.info.from_ram(start).level() or 0
        frontier = [Candidate(start, [], 0, False)]
        for step in range(self.steps):
            found = self.expand(frontier, level)
            if isinstance(found, Candidate):
                logger.info(f"Cleared level {level} after {len(found.presses)} frames")
                return found.presses
            frontier = sorted(found.values(), key=lambda candidate: candidate.score, reverse=True)[: self.beam]
            if not frontier:
                raise RuntimeError(f"Every candidate died at step {step}")
            if step % REPORT_EVERY == 0:
                logger.info(f"step {step}: best score {frontier[0].score}, {len(found)} cells")
        raise RuntimeError(f"No route cleared level {level} within {self.steps} steps")


def replayed(module: Cartridge, route: Route) -> bytearray:
    ram = bytearray(module.RAM_SIZE)
    module.reset(ram, False)
    for buttons in route_frames(route):
        module.step(ram, buttons)
    return ram


@app.command()
def find(slug: str, prefix: Path, output: Path, stages: int, beam: int, steps: int, height_weight: int) -> None:
    module = cartridge(slug)
    wrapper = import_module(f"retrospeedlab.games.speedrun.{slug}").Wrapper
    search = BeamSearch(module, wrapper.ram_info_cls, wrapper.action_table, beam, steps, height_weight)
    route = load_route(prefix)
    for _ in range(stages):
        route = route + compressed(search.run(replayed(module, route)))
        output.write_text(format_route(route), encoding="utf-8")
        logger.info(f"Saved {output} with {sum(frames for _, frames in route)} frames")


if __name__ == "__main__":
    app()
