from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.shared.ram import triple
from retrospeedlab.games.sluicewell import cartridge
from retrospeedlab.games.sluicewell.layout import JAMS, TIMER
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.sluicewell.helpers import booted, press
from tests.games.sluicewell.pilot import fly

FRAME_LIMIT = 60 * 60 * 10

app = typer.Typer()


def pilot() -> list[str]:
    ram = booted(False)
    press(ram, "START", 1)
    presses = ["START", *fly(ram, lambda now: cartridge.won(now), FRAME_LIMIT)]
    if not cartridge.won(bytes(ram)) or ram[JAMS]:
        raise RuntimeError("The pilot never cleared the Flood Gate without a jam")
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
