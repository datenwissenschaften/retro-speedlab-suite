from collections.abc import Iterator

import pytest
import pyxel

from retrospeedlab.engine.cartridge import FRAME_RATE
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.hushbeat import cartridge
from retrospeedlab.games.hushbeat.audio import BARS, VOICES, bar_slot
from retrospeedlab.games.hushbeat.songs import SONGS
from retrospeedlab.games.hushbeat.tuning import BEAT_LADDER, BEATS_PER_BAR
from tests.games.hushbeat.helpers import powered_on


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def test_the_title_screen_draws(console: None) -> None:
    cartridge.draw(bytes(powered_on()))

    assert HEADLESS.screen().any()


def test_every_bar_of_music_lasts_one_bar_at_every_tempo(console: None) -> None:
    for song in range(len(SONGS)):
        for bar in range(BARS):
            for voice in range(VOICES):
                for tempo, frames in enumerate(BEAT_LADDER):
                    seconds = pyxel.sounds[bar_slot(song, bar, voice, tempo)].total_sec()
                    assert seconds is not None
                    assert round(seconds * FRAME_RATE) == frames * BEATS_PER_BAR
