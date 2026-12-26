from collections.abc import Iterator

import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued
from retrospeedlab.games.deepset import cartridge, story
from retrospeedlab.games.deepset.audio import FANFARE_BASE, FIRST_CUE, VOICES
from retrospeedlab.games.deepset.codes import OUTRO
from retrospeedlab.games.deepset.layout import MODE
from retrospeedlab.games.deepset.prologue import INTRO
from retrospeedlab.games.deepset.songs import FAINT_MOTIF, MOTIF
from retrospeedlab.games.deepset.wall import tapping, taps
from tests.games.deepset.helpers import FULL_RUN, press, replay


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def outro_music() -> dict[int, set[tuple[int, int]]]:
    ram = bytearray(next(ram for ram in replay(FULL_RUN, False) if ram[MODE] == OUTRO))
    frames: list[bytes] = []
    while ram[MODE] == OUTRO:
        frames.append(bytes(ram))
        press(ram, "", 1)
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


def test_the_outro_stays_quiet_until_the_fanfare_plays_tams_tune(console: None) -> None:
    homecoming = sum(shot.frames for shot in story.OUTRO.shots[:-1])
    played = outro_music()

    assert story.OUTRO.shots[-1] == story.HOMECOMING
    assert set(played) == {homecoming}
    assert played[homecoming] == {(channel, FANFARE_BASE + channel) for channel in range(VOICES)}


def test_tams_tune_is_tapped_on_the_wall_in_the_intro_and_comes_back_faint_in_the_outro() -> None:
    assert [shot.cue for shot in INTRO.shots if shot.scene == taps] == [MOTIF]
    assert [shot.cue for shot in story.OUTRO.shots if shot.scene == tapping] == [FAINT_MOTIF]
    assert FIRST_CUE[OUTRO] + len(story.OUTRO.shots) == FANFARE_BASE
