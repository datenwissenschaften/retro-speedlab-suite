from collections.abc import Iterator

import pytest
import pyxel

from retrospeedlab.engine.cartridge import FRAME_RATE
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued
from retrospeedlab.games.hushbeat import cartridge
from retrospeedlab.games.hushbeat.audio import BARS, FANFARE_BASE, MOTIF_SOUND, VOICES, bar_slot
from retrospeedlab.games.hushbeat.codes import OUTRO
from retrospeedlab.games.hushbeat.layout import MODE
from retrospeedlab.games.hushbeat.songs import SONGS
from retrospeedlab.games.hushbeat.story import HOMECOMING, WINDING
from retrospeedlab.games.hushbeat.story import OUTRO as OUTRO_SCENES
from retrospeedlab.games.hushbeat.tuning import BEAT_LADDER, BEATS_PER_BAR
from tests.games.hushbeat.helpers import NOTHING, full_run


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def test_every_bar_of_music_lasts_one_bar_at_every_tempo(console: None) -> None:
    for song in range(len(SONGS)):
        for bar in range(BARS):
            for voice in range(VOICES):
                for tempo, frames in enumerate(BEAT_LADDER):
                    seconds = pyxel.sounds[bar_slot(song, bar, voice, tempo)].total_sec()
                    assert seconds is not None
                    assert round(seconds * FRAME_RATE) == frames * BEATS_PER_BAR


def outro_music() -> dict[int, set[tuple[int, int]]]:
    ram = bytearray(next(ram for ram in full_run() if ram[MODE] == OUTRO))
    frames = [bytes(ram)]
    while ram[MODE] == OUTRO:
        cartridge.step(ram, NOTHING)
        frames.append(bytes(ram))
    sheet = CueSheet()
    with cued(sheet):
        for index, frame in enumerate(frames):
            sheet.frame = index
            cartridge.play_sound(frame)
    played: dict[int, set[tuple[int, int]]] = {}
    for cue in sheet.cues:
        if cue.sequences and cue.channels & set(range(VOICES)):
            played.setdefault(cue.frame, set()).add((min(cue.channels), cue.sequences[0][0]))
    return played


def test_the_outro_falls_quiet_until_the_tin_bird_sings_junos_tune(console: None) -> None:
    opens = {
        shot: sum(each.frames for each in OUTRO_SCENES.shots[:index]) for index, shot in enumerate(OUTRO_SCENES.shots)
    }
    played = outro_music()

    assert min(played) == opens[WINDING]
    assert played[opens[WINDING]] == {(0, MOTIF_SOUND)}
    assert played[opens[HOMECOMING]] == {(channel, FANFARE_BASE + channel) for channel in range(VOICES)}
