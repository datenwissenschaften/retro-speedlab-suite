from pathlib import Path
from tempfile import TemporaryDirectory

from loguru import logger

from retrospeedlab.engine.collection import load_collection
from retrospeedlab.runner.allocation import static_workers
from retrospeedlab.runner.game_config import GAME_CONFIG, OFF_TURN, write_game_config
from retrospeedlab.runner.settings import load_settings
from retrospeedlab.search.environment.factory import make_environment
from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun.runner import SegmentRunner
from retrospeedlab.search.workflow.wrapper import WrapperClass, game_wrapper

POWER_ON_FRAMES = 300


def power_on(wrapper: WrapperClass, config: Path) -> None:
    runner = SegmentRunner(make_environment(wrapper, load_config(config)))
    runner.power_on()
    table = runner.wrapper.action_table
    presses = table.reshape(-1, table.shape[-1])
    for frame in range(POWER_ON_FRAMES):
        runner.press(presses[frame % len(presses)])


def power_on_every_game(config: Path) -> None:
    settings = load_settings(config)
    slugs = [game.slug for game in load_collection(settings.collection).games]
    with TemporaryDirectory() as scratch:
        checked = settings.model_copy(update={"working": Path(scratch)})
        for slug in slugs:
            power_on(
                game_wrapper(slug),
                write_game_config(checked, slug, OFF_TURN, static_workers(checked.search.speedrun), None, GAME_CONFIG),
            )
            logger.info(f"{slug} powers on and runs {POWER_ON_FRAMES} frames")
    logger.info(f"All {len(slugs)} games power on through this core and engine")
