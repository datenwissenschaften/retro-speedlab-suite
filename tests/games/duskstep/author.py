from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.duskstep import cartridge
from retrospeedlab.games.duskstep.codes import CLEAR, FINALE, PLAY
from retrospeedlab.games.duskstep.layout import MODE, ROUTE, STUMBLES, TIMER
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.duskstep.helpers import NOTHING, booted, skip_story
from tests.games.duskstep.pilot import run_until

ROUTE_STEPS = 1500
BEAM = 64

app = typer.Typer()


def route_done(ram: Memory) -> bool:
    return ram[MODE] in (CLEAR, FINALE)


def pilot() -> list[str]:
    ram = booted(False)
    skip_story(ram)
    presses = ["START", "A"]
    while not cartridge.won(bytes(ram)):
        if ram[MODE] != PLAY:
            cartridge.step(ram, NOTHING)
            presses.append("")
            continue
        route = ram[ROUTE]
        found = run_until(ram, route_done, ROUTE_STEPS, BEAM)
        if found is None:
            raise RuntimeError(f"The pilot found no way through route {route + 1}")
        logger.info(f"Route {route + 1} in {len(found)} frames")
        presses += found
    if word(ram, STUMBLES):
        logger.info(f"The pilot stumbled {word(ram, STUMBLES)} times")
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
