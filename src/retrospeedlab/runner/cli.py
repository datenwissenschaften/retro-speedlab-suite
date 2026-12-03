import signal
from pathlib import Path
from types import FrameType

import sentry_sdk
import typer
from loguru import logger

from retrospeedlab.runner.lab.start import start_lab, start_lab_on
from retrospeedlab.runner.power_on import power_on_every_game
from retrospeedlab.runner.rotation import take_turns
from retrospeedlab.runner.settings import load_settings
from retrospeedlab.search.logger import LOG_LEVEL, setup_logging
from retrospeedlab.search.workflow.speedrun import speedrun
from retrospeedlab.search.workflow.wrapper import game_wrapper

SIGNAL_EXIT = 128

app = typer.Typer()


@app.callback()
def report_errors() -> None:
    setup_logging(LOG_LEVEL)


def stopped(number: int, frame: FrameType | None) -> None:
    logger.info(f"The runner stops on {signal.Signals(number).name}")
    sentry_sdk.get_client().close()
    raise SystemExit(SIGNAL_EXIT + number)


@app.command()
def rotate(config: Path) -> None:
    signal.signal(signal.SIGTERM, stopped)
    take_turns(config)


@app.command()
def search(slug: str, config: Path) -> None:
    signal.signal(signal.SIGTERM, stopped)
    speedrun(game_wrapper(slug), config)


@app.command()
def lab(config: Path) -> None:
    start_lab(load_settings(config))


@app.command()
def lab_game(config: Path, slug: str) -> None:
    start_lab_on(load_settings(config), slug)


@app.command()
def power_on(config: Path) -> None:
    power_on_every_game(config)
