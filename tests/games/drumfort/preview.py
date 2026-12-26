from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.arcade import preview
from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.engine.route import Route
from retrospeedlab.games.drumfort.stages import STAGES
from retrospeedlab.games.drumfort.story import OUTRO
from retrospeedlab.games.speedrun.routes import RUNS, format_route
from tests.games.drumfort.pilot import stage_route

SLUG = "drumfort"
COLLECTION = GAMES_COLLECTION
FULL_ROUTE = RUNS / SLUG / "full.route"
RENDERS = Path("renders") / SLUG
FRAME_LIMIT = 60000
WIN_SCREEN_FRAMES = 480
VICTORY_FRAMES = OUTRO.frames + WIN_SCREEN_FRAMES
STILL_EVERY = 600
WHOLE_RUN = 100000

app = typer.Typer()


def full_run() -> Route:
    return stage_route(len(STAGES), FRAME_LIMIT) + (("", VICTORY_FRAMES),)


@app.command()
def route() -> None:
    FULL_ROUTE.parent.mkdir(parents=True, exist_ok=True)
    FULL_ROUTE.write_text(format_route(full_run()), encoding="utf-8")
    logger.info(f"Saved the full run to {FULL_ROUTE}")


@app.command()
def video() -> None:
    preview.video(SLUG, False, FULL_ROUTE, RENDERS / "full-run.mp4", 0, WHOLE_RUN)


@app.command()
def stills() -> None:
    preview.stills(SLUG, False, FULL_ROUTE, RENDERS / "stills", STILL_EVERY)


@app.command()
def sheet() -> None:
    preview.sheet(SLUG, RENDERS / "contact-sheet.png")


if __name__ == "__main__":
    app()
