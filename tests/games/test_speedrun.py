from importlib import import_module
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name, load_collection
from retrospeedlab.engine.console import Console
from retrospeedlab.games.shared.pad import BUTTON_NAMES, buttons_of
from retrospeedlab.search.route.route_map import RouteMap

SLUGS = [game.slug for game in load_collection(GAMES_COLLECTION).games]
# Tiltknight drops its ball straight from the title, every other game opens with an intro.
FIRST_MODES = {slug: "INTRO" for slug in SLUGS} | {"tiltknight": "PLUNGE"}
START_SLOT = BUTTON_NAMES.index("START")


def speedrun(slug: str) -> ModuleType:
    return import_module(f"retrospeedlab.games.speedrun.{slug}")


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_the_wrapper_reads_the_console_ram(slug: str, tmp_path: Path) -> None:
    console = Console(GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, slug), False)
    wrapper = speedrun(slug).Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    codes = import_module(f"retrospeedlab.games.{slug}.codes")
    assert wrapper.read_ram().mode == getattr(codes, FIRST_MODES[slug])


@pytest.mark.parametrize("slug", SLUGS, ids=SLUGS)
def test_one_action_presses_start(slug: str) -> None:
    assert speedrun(slug).ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1
