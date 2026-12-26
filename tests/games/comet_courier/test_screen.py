from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued
from retrospeedlab.games.comet_courier import cartridge
from retrospeedlab.games.comet_courier.audio import FANFARE_SOUND, MUSIC_BOX_SOUND, MUSIC_CHANNELS
from retrospeedlab.games.comet_courier.codes import OUTRO, PLAY
from retrospeedlab.games.comet_courier.epilogue import HOMECOMING, KNOCK
from retrospeedlab.games.comet_courier.layout import MODE
from retrospeedlab.games.comet_courier.story import OUTRO as OUTRO_SCENES
from tests.games.comet_courier.helpers import FULL_RUN, NOTHING, replay

BUSY_SCREEN_COLORS = 8
PLAY_FRAME = 600


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def frame_at(index: int) -> bytes:
    for number, ram in enumerate(replay(FULL_RUN)):
        if number == index:
            return ram
    raise IndexError(f"The run has fewer than {index} frames")


def test_draw_paints_a_busy_play_screen(console: None) -> None:
    ram = frame_at(PLAY_FRAME)
    assert ram[MODE] == PLAY
    cartridge.draw(ram)
    screen = HEADLESS.screen()

    assert screen.shape == (240, 256, 3)
    assert len(np.unique(screen.reshape(-1, 3), axis=0)) >= BUSY_SCREEN_COLORS


def outro_music() -> dict[int, set[tuple[int, ...]]]:
    sheet = CueSheet()
    frames = [ram for ram in replay(FULL_RUN) if ram[MODE] == OUTRO]
    ram = bytearray(frames[-1])
    while ram[MODE] == OUTRO:
        cartridge.step(ram, NOTHING)
        frames.append(bytes(ram))
    with cued(sheet):
        for index, ram in enumerate(frames):
            sheet.frame = index
            cartridge.play_sound(ram)
    played: dict[int, set[tuple[int, ...]]] = {}
    for cue in sheet.cues:
        if cue.sequences and cue.channels & set(MUSIC_CHANNELS):
            played.setdefault(cue.frame, set()).add((min(cue.channels), *cue.sequences[0]))
    return played


def test_the_outro_falls_quiet_until_the_music_box_plays_pips_theme(console: None) -> None:
    opens = {
        shot: sum(each.frames for each in OUTRO_SCENES.shots[:index]) for index, shot in enumerate(OUTRO_SCENES.shots)
    }
    played = outro_music()

    assert played[opens[KNOCK]] == {(MUSIC_CHANNELS[0], MUSIC_BOX_SOUND)}
    assert min(played) == opens[KNOCK]
    fanfare = {(channel, FANFARE_SOUND + channel) for channel in MUSIC_CHANNELS}
    assert played[opens[HOMECOMING]] == fanfare
