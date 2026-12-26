from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.shared.ram import Memory, triple
from retrospeedlab.games.speedrun.routes import compressed, format_route
from retrospeedlab.games.windrung import cartridge
from retrospeedlab.games.windrung.codes import CLEAR, FINALE, PLAY
from retrospeedlab.games.windrung.layout import DELIVERY, MODE, POPS, SKY, TIMER
from tests.games.windrung.helpers import NOTHING, booted, press
from tests.games.windrung.pilot import fly_course

SETTLED = (CLEAR, FINALE)

app = typer.Typer()


def delivered(ram: Memory) -> bool:
    return ram[MODE] in SETTLED


def pilot() -> list[str]:
    ram = booted(False)
    press(ram, "START", 1)
    press(ram, "A", 1)
    presses = ["START", "A"]
    while not cartridge.won(bytes(ram)):
        if ram[MODE] != PLAY:
            cartridge.step(ram, NOTHING)
            presses.append("")
            continue
        where = (ram[SKY], ram[DELIVERY])
        found = fly_course(ram, delivered)
        if found is None:
            raise RuntimeError(f"The pilot found no way through sky {where[0] + 1} letter {where[1] + 1}")
        logger.info(f"Sky {where[0] + 1} letter {where[1] + 1} in {len(found)} frames")
        presses += found
    if ram[POPS]:
        raise RuntimeError("The pilot popped on the way")
    logger.info(f"Won in {triple(ram, TIMER)} frames, {len(presses)} route frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
