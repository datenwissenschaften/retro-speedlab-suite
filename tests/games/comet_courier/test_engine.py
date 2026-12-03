from pathlib import Path

import numpy as np

from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.comet_courier import cartridge
from retrospeedlab.games.comet_courier.codes import INTRO
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.comet_courier import Wrapper
from retrospeedlab.search.route.route_map import RouteMap

COLLECTION = GAMES_COLLECTION
SLUG = "comet_courier"


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, cartridge_name(COLLECTION, SLUG))

    assert loaded.TITLE == cartridge.TITLE


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, SLUG), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO
