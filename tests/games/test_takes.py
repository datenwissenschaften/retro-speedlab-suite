import pytest
import pyxel

from retrospeedlab.arcade.console import cartridge, frames
from retrospeedlab.arcade.site import RECORD_ROUTE, music_round, site_games
from retrospeedlab.engine.cartridge import Cartridge, Takes
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.experiments import EXPERIMENTS
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

SLUGS = [game.slug for game in site_games()]
TAKEN = [slug for slug in SLUGS if isinstance(cartridge(slug), Takes)]


def staged(slug: str) -> Cartridge:
    module = cartridge(slug)
    HEADLESS.stage(slug, module)
    return module


def seconds(sound: int) -> float:
    found = pyxel.sounds[sound].total_sec()
    assert found is not None, f"sound {sound} loops by itself instead of playing once through"
    return found


def voice_lengths() -> list[list[float]]:
    return [[sum(seconds(sound) for sound in seq) for seq in music.seqs if seq] for music in pyxel.musics]


@pytest.mark.parametrize("slug", SLUGS)
def test_a_game_with_takes_runs_exactly_them_in_its_music_round(slug: str) -> None:
    module = cartridge(slug)
    found = music_round(slug)

    if found is None:
        assert not isinstance(module, Takes)
        return
    assert isinstance(module, Takes)
    assert EXPERIMENTS[found].variants == module.TAKES


@pytest.mark.parametrize("slug", TAKEN)
def test_every_take_renders_and_its_voices_are_equally_long(slug: str) -> None:
    module = staged(slug)
    assert isinstance(module, Takes)
    for take in module.TAKES:
        module.load_take(take)
        for lengths in voice_lengths():
            assert lengths == pytest.approx([lengths[0]] * len(lengths)), take
    module.load_take(module.TAKES[0])


@pytest.mark.parametrize("slug", TAKEN)
def test_a_challenger_replays_every_ram_frame_of_the_current_take(slug: str) -> None:
    module = staged(slug)
    assert isinstance(module, Takes)
    route = load_route(RUNS / slug / RECORD_ROUTE)
    played: list[list[bytes]] = []
    for take in reversed(module.TAKES):
        module.load_take(take)
        played.append(list(frames(module, False, route_frames(route))))

    assert all(ram == played[0] for ram in played)
