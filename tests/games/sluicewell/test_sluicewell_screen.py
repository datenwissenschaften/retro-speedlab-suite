from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued
from retrospeedlab.games.sluicewell import cartridge
from retrospeedlab.games.sluicewell.audio import HOMECOMING_BASE, KETTLE_SOUND, VOICES
from retrospeedlab.games.sluicewell.codes import OUTRO, OVER
from retrospeedlab.games.sluicewell.epilogue import HOMECOMING, WAITING, WHISTLE
from retrospeedlab.games.sluicewell.layout import MODE
from retrospeedlab.games.sluicewell.story import OUTRO as OUTRO_SCENES
from tests.games.sluicewell.helpers import booted, full_run, press, tap

BUSY_SCREEN_COLORS = 8
TITLE_WAIT = 30
JAM_LIMIT = 4000


def busy(ram: bytes) -> bool:
    cartridge.draw(ram)
    screen = HEADLESS.screen()
    return screen.shape == (240, 256, 3) and len(np.unique(screen.reshape(-1, 3), axis=0)) >= BUSY_SCREEN_COLORS


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def test_the_endless_game_over_draws(console: None) -> None:
    ram = booted(True)
    press(ram, "", TITLE_WAIT)
    press(ram, "SELECT", 1)
    for _ in range(JAM_LIMIT):
        if ram[MODE] == OVER:
            break
        tap(ram, "UP")
    assert ram[MODE] == OVER and busy(bytes(ram))


def outro_music() -> dict[int, set[tuple[int, int]]]:
    sheet = CueSheet()
    frames = [ram for ram in full_run() if ram[MODE] == OUTRO]
    with cued(sheet):
        for index, ram in enumerate(frames):
            sheet.frame = index
            cartridge.play_sound(ram)
    played: dict[int, set[tuple[int, int]]] = {}
    for cue in sheet.cues:
        if cue.sequences and cue.channels & set(range(VOICES)):
            played.setdefault(cue.frame, set()).add((min(cue.channels), cue.sequences[0][0]))
    return played


def test_the_outro_falls_quiet_until_wrens_kettle_whistles_her_theme(console: None) -> None:
    opens = {
        shot: sum(each.frames for each in OUTRO_SCENES.shots[:index]) for index, shot in enumerate(OUTRO_SCENES.shots)
    }
    played = outro_music()

    assert not [frame for frame in played if opens[WAITING] <= frame < opens[WHISTLE]]
    assert played[opens[WHISTLE]] == {(0, KETTLE_SOUND)}
    assert played[opens[HOMECOMING]] == {(channel, HOMECOMING_BASE + channel) for channel in range(VOICES)}
