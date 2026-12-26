from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.scarabogey import cartridge
from retrospeedlab.games.scarabogey.codes import AIM, WIN
from retrospeedlab.games.scarabogey.layout import BALL_X, BALL_Y, HEADING, MODE, TIMER
from retrospeedlab.games.scarabogey.stage import hole_of
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.speedrun.routes import compressed, format_route
from tests.games.scarabogey.pilot import plan, shot_presses

FRAME_LIMIT = 60 * 60 * 10

app = typer.Typer()


def next_presses(ram: bytearray) -> list[str]:
    if ram[MODE] != AIM:
        return [""]
    shot, flight = plan(hole_of(ram), triple(ram, BALL_X), triple(ram, BALL_Y), word(ram, HEADING))
    return shot_presses(word(ram, HEADING), shot, flight)


def pilot_run() -> list[str]:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    presses = ["START", "A"]
    for names in presses:
        cartridge.step(ram, buttons_of(names))
    while ram[MODE] != WIN:
        if len(presses) >= FRAME_LIMIT:
            raise RuntimeError("The pilot never reached the win screen")
        for names in next_presses(ram):
            presses.append(names)
            cartridge.step(ram, buttons_of(names))
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot_run())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
