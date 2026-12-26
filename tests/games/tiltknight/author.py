from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.speedrun.routes import compressed, format_route
from retrospeedlab.games.tiltknight import cartridge
from retrospeedlab.games.tiltknight.layout import DROPS, TIMER, TOP_FLOOR
from tests.games.tiltknight.helpers import booted, skip_story
from tests.games.tiltknight.pilot import fly

FRAME_LIMIT = 60 * 60 * 12
# The route plays on past the fireworks into the outro.
OUTRO_LEAD = 200

app = typer.Typer()


def pilot() -> list[str]:
    ram = booted(False)
    skip_story(ram)
    floors: list[int] = []

    def done(now: bytearray) -> bool:
        if now[TOP_FLOOR] > len(floors):
            floors.append(triple(now, TIMER))
            logger.info(f"Reached floor {now[TOP_FLOOR] + 1} at {triple(now, TIMER)} frames")
        return cartridge.won(bytes(now))

    presses = ["START", "A", *fly(ram, done, FRAME_LIMIT), *[""] * OUTRO_LEAD]
    if not cartridge.won(bytes(ram)) or word(ram, DROPS):
        raise RuntimeError("The pilot never rang down the Bell Tyrant without a drain")
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
