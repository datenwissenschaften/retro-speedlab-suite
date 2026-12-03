from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.floeporter import cartridge
from retrospeedlab.games.floeporter.layout import TIMER, UNDOS
from retrospeedlab.games.shared.ram import triple
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.floeporter.helpers import booted, press
from tests.games.floeporter.pilot import fly

FRAME_LIMIT = 60 * 60 * 15

app = typer.Typer()


def pilot() -> list[str]:
    ram = booted(False)
    press(ram, "START", 1)
    presses = ["START", *fly(ram, lambda now: cartridge.won(bytes(now)), FRAME_LIMIT)]
    if not cartridge.won(bytes(ram)) or ram[UNDOS]:
        raise RuntimeError("The pilot never delivered every crate")
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
