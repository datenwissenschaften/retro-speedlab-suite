from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.fusehop import cartridge
from retrospeedlab.games.fusehop.codes import CLEAR, FINALE, PLAY
from retrospeedlab.games.fusehop.layout import CHAMBER, FALLS, MINE, MODE, TIMER
from retrospeedlab.games.fusehop.stage import at_borer
from retrospeedlab.games.shared.ram import Memory, triple
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.fusehop.borer_pilot import defeat_borer
from tests.games.fusehop.helpers import NOTHING, booted, press
from tests.games.fusehop.pilot import clear_chamber

SETTLED = (CLEAR, FINALE)
ORDERS = 6

app = typer.Typer()


def chamber_done(ram: Memory) -> bool:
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
        where = (ram[MINE], ram[CHAMBER])
        found = defeat_borer(ram) if at_borer(ram) else clear_chamber(ram, chamber_done, ORDERS)
        if found is None:
            raise RuntimeError(f"The pilot found no way through mine {where[0] + 1} chamber {where[1] + 1}")
        logger.info(f"Mine {where[0] + 1} chamber {where[1] + 1} in {len(found)} frames")
        presses += found
    if ram[FALLS]:
        raise RuntimeError("The pilot was hurt on the way")
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
