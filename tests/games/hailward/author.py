from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.hailward import cartridge
from retrospeedlab.games.hailward.layout import RETRIES, TIMER
from retrospeedlab.games.shared.ram import triple
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.hailward.helpers import booted, press
from tests.games.hailward.pilot import fly

FRAME_LIMIT = 60 * 60 * 8

app = typer.Typer()


def pilot() -> list[str]:
    ram = booted(False)
    press(ram, "START", 1)
    press(ram, "A", 1)
    presses = ["START", "A", *fly(ram, lambda now: cartridge.won(bytes(now)), FRAME_LIMIT)]
    if not cartridge.won(bytes(ram)) or ram[RETRIES]:
        raise RuntimeError("The pilot never melted the Hailcrown without a dark village")
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
