from dataclasses import dataclass
from multiprocessing import Pool

import typer
from loguru import logger

from retrospeedlab.engine.route import Route
from retrospeedlab.games.cinderhook import cartridge
from retrospeedlab.games.cinderhook.codes import DYING
from retrospeedlab.games.cinderhook.endless_levels import LIBRARY
from retrospeedlab.games.cinderhook.layout import MODE
from retrospeedlab.games.speedrun.cinderhook import ACTIONS
from retrospeedlab.games.speedrun.routes import compressed, route_frames
from tests.games.cinderhook.author import PRESSES, Line, chosen, key, score
from tests.games.cinderhook.endless_bot import (
    RECIPES,
    Junction,
    chunk_key,
    crossed,
    level_set,
    load_recipes,
    pair_key,
    posed,
    reached,
    recipe_for,
    save_recipes,
)

app = typer.Typer()


@dataclass(slots=True, frozen=True)
class Search:
    key: str
    junction: Junction
    beam: int
    steps: int


def distinct(found: tuple[Junction, ...]) -> dict[str, Junction]:
    pairs: dict[str, Junction] = {}
    for junction in found:
        pairs.setdefault(pair_key(junction), junction)
    return pairs


def advance(line: Line, press: tuple[tuple[bool, ...], ...], names: tuple[str, ...], junction: Junction) -> Line | None:
    ram = bytearray(line.ram)
    for index, buttons in enumerate(press):
        cartridge.step(ram, buttons)
        if ram[MODE] == DYING:
            return None
        if reached(ram, junction):
            return Line(ram, line.presses + list(names[: index + 1]))
    return Line(ram, line.presses + list(names))


def search(task: Search) -> tuple[Search, Route | None]:
    frontier = [Line(posed(task.junction), [])]
    for _ in range(task.steps):
        found: dict[tuple[int, ...], Line] = {}
        for line in frontier:
            for name, press in PRESSES:
                child = advance(line, press, tuple(ACTIONS[name]), task.junction)
                if child is None:
                    continue
                if reached(child.ram, task.junction):
                    return task, compressed(child.presses)
                found.setdefault(key(child.ram), child)
        if not found:
            break
        frontier = chosen(found, task.beam)
    logger.warning(f"Junction {task.key} was not crossed, best score {score(frontier[0].ram)}")
    return task, None


def solve(tasks: list[Search], recipes: dict[str, Route], workers: int) -> None:
    with Pool(workers) as pool:
        for task, route in pool.imap_unordered(search, tasks):
            if route is None:
                continue
            if not crossed(posed(task.junction), task.junction, route_frames(route)):
                raise RuntimeError(f"The recipe of junction {task.key} does not replay")
            recipes[task.key] = route
            save_recipes(recipes)
            logger.info(f"Junction {task.key} crossed in {sum(frames for _, frames in route)} frames")


@app.command()
def record(beam: int, steps: int, workers: int) -> None:
    recipes = load_recipes() if RECIPES.is_file() else {}
    pairs = distinct(level_set())
    firsts = {chunk_key(junction): junction for junction in reversed(pairs.values())}
    if len(firsts) != len(LIBRARY):
        raise RuntimeError(f"The level set uses {len(firsts)} of {len(LIBRARY)} chunks")
    solve([Search(name, each, beam, steps) for name, each in firsts.items() if name not in recipes], recipes, workers)
    failing = [
        Search(name, each, beam, steps)
        for name, each in pairs.items()
        if name not in recipes and not crossed(posed(each), each, route_frames(recipe_for(recipes, each)))
    ]
    logger.info(f"{len(failing)} of {len(pairs)} junctions need their own recipe")
    solve(failing, recipes, workers)


if __name__ == "__main__":
    app()
