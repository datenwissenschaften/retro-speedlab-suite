from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued
from retrospeedlab.games.scarabogey import cartridge
from retrospeedlab.games.scarabogey.audio import FANFARE_SOUND, KAZOO_SOUND, MUSIC_CHANNELS
from retrospeedlab.games.scarabogey.codes import AIM, CROWNED, INTRO, METER, OUTRO, ROLL, STORY, SUNK, WIN
from retrospeedlab.games.scarabogey.epilogue import HOMECOMING, KAZOO
from retrospeedlab.games.scarabogey.layout import MODE
from retrospeedlab.games.scarabogey.story import OUTRO as OUTRO_SCENES
from tests.games.scarabogey.helpers import full_run, powered_on

BUSY_SCREEN_COLORS = 10
SOUND_STRIDE = 5


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def first_in(mode: int) -> bytes:
    return next(ram for ram in full_run() if ram[MODE] == mode)


def colours() -> int:
    return len(np.unique(HEADLESS.screen().reshape(-1, 3), axis=0))


def test_draw_paints_a_busy_hole(console: None) -> None:
    rolling = [ram for ram in full_run() if ram[MODE] == ROLL]
    cartridge.draw(rolling[len(rolling) // 2])
    assert HEADLESS.screen().shape == (240, 256, 3)
    assert colours() >= BUSY_SCREEN_COLORS


def test_every_screen_draws(console: None) -> None:
    modes = (STORY, INTRO, AIM, METER, ROLL, SUNK, CROWNED, OUTRO)
    screens = (powered_on(False), powered_on(True), *(first_in(mode) for mode in modes))
    for ram in (*screens, full_run()[-1]):
        cartridge.draw(bytes(ram))
        assert HEADLESS.screen().any()
    assert full_run()[-1][MODE] == WIN


def test_play_sound_handles_the_run(console: None) -> None:
    for ram in full_run()[::SOUND_STRIDE]:
        cartridge.play_sound(ram)


def outro_music() -> dict[int, set[tuple[int, ...]]]:
    sheet = CueSheet()
    frames = [ram for ram in full_run() if ram[MODE] == OUTRO]
    with cued(sheet):
        for index, ram in enumerate(frames):
            sheet.frame = index
            cartridge.play_sound(ram)
    played: dict[int, set[tuple[int, ...]]] = {}
    for cue in sheet.cues:
        if cue.sequences and cue.channels & set(MUSIC_CHANNELS):
            played.setdefault(cue.frame, set()).add((min(cue.channels), *cue.sequences[0]))
    return played


def test_the_outro_falls_quiet_until_grans_kazoo_plays_her_tune(console: None) -> None:
    opens = {
        shot: sum(each.frames for each in OUTRO_SCENES.shots[:index]) for index, shot in enumerate(OUTRO_SCENES.shots)
    }
    played = outro_music()

    assert played[opens[KAZOO]] == {(MUSIC_CHANNELS[0], KAZOO_SOUND)}
    assert min(played) == opens[KAZOO]
    assert played[opens[HOMECOMING]] == {(channel, FANFARE_SOUND + channel) for channel in MUSIC_CHANNELS}
