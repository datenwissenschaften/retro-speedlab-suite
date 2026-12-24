from pathlib import Path

import typer

from retrospeedlab.runner.lab.run import verify_command
from retrospeedlab.search.speedrun.run import app

MODULE_ARGS = 5


def test_the_replay_check_passes_arguments_the_speedrun_cli_accepts() -> None:
    command = verify_command("comet_courier", Path("lab.yaml"), Path("routes.json"))
    cli = typer.main.get_command(app)
    context = cli.make_context("run", command[MODULE_ARGS:])
    assert context.params == {"slug": "comet_courier", "config": "lab.yaml", "routes_file": "routes.json"}
