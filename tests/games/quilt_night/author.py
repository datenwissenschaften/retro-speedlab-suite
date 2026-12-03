from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.quilt_night import cartridge
from retrospeedlab.games.quilt_night.layout import CATCHES, LEVEL, MISHAPS, TIMER
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.quilt_night.helpers import booted
from tests.games.quilt_night.pilot import THOROUGH, driver_presses

FRAME_LIMIT = 60 * 60 * 10

app = typer.Typer()


def pilot() -> list[str]:
    ram = booted(False)
    presses: list[str] = []
    quilt = 0
    while not cartridge.won(bytes(ram)):
        if len(presses) > FRAME_LIMIT:
            raise RuntimeError("The pilot never sewed the last quilt")
        for held in driver_presses(ram, THOROUGH):
            presses.append(held)
            cartridge.step(ram, buttons_of(held))
        if ram[LEVEL] != quilt:
            logger.info(f"Quilt {quilt + 1} sewn at frame {len(presses)}")
            quilt = ram[LEVEL]
    logger.info(f"Won in {triple(ram, TIMER)} frames, {word(ram, CATCHES)} moths sewn in, {word(ram, MISHAPS)} slips")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
