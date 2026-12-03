from pathlib import Path

import numpy as np
import typer
from loguru import logger
from zenith_pilot import stage_route

from retrospeedlab.arcade import preview
from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.engine.console import Console
from retrospeedlab.engine.movie import record
from retrospeedlab.engine.video import Encoder, render_video
from retrospeedlab.games.speedrun.routes import RUNS, format_route, load_route, route_frames
from retrospeedlab.games.zenith_rush.stages import STAGES

SLUG = "zenith_rush"
CARTRIDGE = f"retrospeedlab.games.{SLUG}.cartridge"
COLLECTION = GAMES_COLLECTION
ROUTE = Path(__file__).parent / "stage1.route"
RENDERS = Path("renders") / SLUG
FULL_ROUTE = RUNS / SLUG / "full.route"
PREVIEW_FRAMES = 1800
STAGE_FRAME_LIMIT = 9000
FULL_FRAME_LIMIT = 40000
VICTORY_FRAMES = 420
STILL_EVERY = 300

app = typer.Typer()


@app.command()
def route() -> None:
    ROUTE.write_text(format_route(stage_route(1, STAGE_FRAME_LIMIT)), encoding="utf-8")
    logger.info(f"Saved the stage 1 route to {ROUTE}")


@app.command()
def video() -> None:
    preview.video(SLUG, False, ROUTE, RENDERS / "stage1.mp4", 0, PREVIEW_FRAMES)


def render_with_sound(route_file: Path, output: Path) -> None:
    pressed = np.array(list(route_frames(load_route(route_file))), dtype=np.int8)
    movie = record(Console(COLLECTION, CARTRIDGE, False), pressed)
    logger.info(f"Rendered {render_video(movie, COLLECTION, output, Encoder.X264)}")


@app.command()
def soundtrack() -> None:
    render_with_sound(ROUTE, RENDERS / "stage1-sound.mp4")


@app.command()
def full() -> None:
    RENDERS.mkdir(parents=True, exist_ok=True)
    run = stage_route(len(STAGES), FULL_FRAME_LIMIT) + (("", VICTORY_FRAMES),)
    FULL_ROUTE.write_text(format_route(run), encoding="utf-8")
    render_with_sound(FULL_ROUTE, RENDERS / "full-run.mp4")


@app.command()
def sheet() -> None:
    preview.sheet(SLUG, RENDERS / "contact-sheet.png")


@app.command()
def stills() -> None:
    preview.stills(SLUG, False, ROUTE, RENDERS / "stills", STILL_EVERY)


if __name__ == "__main__":
    app()
