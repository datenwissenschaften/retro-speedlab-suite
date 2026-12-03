from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.engine.launcher import install_launcher
from retrospeedlab.engine.movie import load_movie
from retrospeedlab.engine.video import Encoder, render_video
from retrospeedlab.engine.web import build_web

LAUNCHER = "pyxel"

app = typer.Typer()


@app.command()
def video(collection: Path, movie: Path, output: Path, encoder: Encoder) -> None:
    logger.info(f"Rendered {render_video(load_movie(movie), collection, output, encoder)}")


@app.command()
def web(collection: Path, cartridge: str, output: Path) -> None:
    launcher = install_launcher(output / LAUNCHER).relative_to(output).as_posix()
    logger.info(f"The browser plays {cartridge} from {build_web(collection, cartridge, output, launcher)}")


if __name__ == "__main__":
    app()
