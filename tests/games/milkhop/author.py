from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.milkhop import cartridge
from retrospeedlab.games.milkhop.layout import DELIVERED_COUNT, DISTRICT, MISHAPS, TIMER
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.milkhop.helpers import NOTHING, booted, press
from tests.games.milkhop.pilot import deliver_next, ready

CROSSING_LIMIT = 1500

app = typer.Typer()


def pilot() -> list[str]:
    ram = booted(False)
    press(ram, "START", 1)
    press(ram, "A", 1)
    presses = ["START", "A"]
    while not cartridge.won(bytes(ram)):
        if not ready(ram):
            cartridge.step(ram, NOTHING)
            presses.append("")
            continue
        where = (ram[DISTRICT], ram[DELIVERED_COUNT])
        found = deliver_next(ram, CROSSING_LIMIT)
        if found is None:
            raise RuntimeError(f"The pilot found no way to delivery {where[1] + 1} of district {where[0] + 1}")
        logger.info(f"District {where[0] + 1} delivery {where[1] + 1} in {len(found)} frames")
        presses += found
    if word(ram, MISHAPS):
        raise RuntimeError("The pilot had a mishap on the way")
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
