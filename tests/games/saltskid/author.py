from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.saltskid import cartridge
from retrospeedlab.games.saltskid.codes import WIN
from retrospeedlab.games.saltskid.layout import MODE, TIMER
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import triple
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.saltskid.pilot import driver

FRAME_LIMIT = 60 * 60 * 10

app = typer.Typer()


def pilot_run() -> list[str]:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    presses: list[str] = []
    while ram[MODE] != WIN:
        if len(presses) >= FRAME_LIMIT:
            raise RuntimeError("The pilot never reached the win screen")
        presses.append(driver(ram))
        cartridge.step(ram, buttons_of(presses[-1]))
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot_run())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
