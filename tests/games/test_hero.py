import pytest

from retrospeedlab.arcade.console import cartridge, frames
from retrospeedlab.arcade.site import site_games
from retrospeedlab.engine.cartridge import RAM_SIZE, SCREEN_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

SLUGS = [game.slug for game in site_games()]
ROUTES = RUNS
ON_SCREEN_SHARE = 0.95


@pytest.mark.parametrize("slug", SLUGS)
def test_the_title_shows_no_hero_and_no_death(slug: str) -> None:
    module = cartridge(slug)
    ram = bytearray(module.RAM_SIZE)
    module.reset(ram, False)
    assert len(ram) == RAM_SIZE and module.hero(bytes(ram)) is None and not module.dead(bytes(ram))


@pytest.mark.parametrize("slug", SLUGS)
def test_the_hero_stays_where_the_screen_looks_along_the_record_route(slug: str) -> None:
    module = cartridge(slug)
    route = route_frames(load_route(ROUTES / slug / "full.route"))
    seen: list[bool] = []
    for ram in frames(module, False, route):
        spot = module.hero(ram)
        if spot is None:
            continue
        left, top = module.camera(ram)
        seen.append(0 <= spot[1] - left < SCREEN_WIDTH and 0 <= spot[2] - top < SCREEN_HEIGHT)
    assert seen and sum(seen) >= ON_SCREEN_SHARE * len(seen)
