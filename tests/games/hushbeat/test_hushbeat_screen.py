from collections.abc import Iterator

import numpy as np
import pytest
import pyxel

from retrospeedlab.engine.cartridge import FRAME_RATE
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.hushbeat import cartridge
from retrospeedlab.games.hushbeat.audio import BARS, VOICES, bar_slot
from retrospeedlab.games.hushbeat.songs import SONGS
from retrospeedlab.games.hushbeat.tuning import BEAT_LADDER, BEATS_PER_BAR
from tests.games.hushbeat.helpers import full_run, powered_on

BUSY_SCREEN_COLORS = 8
DRAW_EVERY = 45


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def test_every_moment_of_the_run_draws_a_busy_screen(console: None) -> None:
    for index, ram in enumerate(full_run()):
        if index % DRAW_EVERY:
            continue
        cartridge.draw(ram)
        screen = HEADLESS.screen()
        assert screen.shape == (240, 256, 3)
        assert len(np.unique(screen.reshape(-1, 3), axis=0)) >= BUSY_SCREEN_COLORS, index


def test_the_title_screen_draws(console: None) -> None:
    cartridge.draw(bytes(powered_on()))

    assert HEADLESS.screen().any()


def test_play_sound_handles_every_frame_of_the_run(console: None) -> None:
    for ram in full_run():
        cartridge.play_sound(ram)


def test_every_bar_of_music_lasts_one_bar_at_every_tempo(console: None) -> None:
    for song in range(len(SONGS)):
        for bar in range(BARS):
            for voice in range(VOICES):
                for tempo, frames in enumerate(BEAT_LADDER):
                    seconds = pyxel.sounds[bar_slot(song, bar, voice, tempo)].total_sec()
                    assert seconds is not None
                    assert round(seconds * FRAME_RATE) == frames * BEATS_PER_BAR
