from collections.abc import Iterator

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued
from retrospeedlab.games.milkhop import cartridge
from retrospeedlab.games.milkhop.audio import FANFARE_BASE, MOTIF_SOUND, VOICES
from retrospeedlab.games.milkhop.codes import DRIFTED, LOST, OUTRO, OVER, SPILL, SPLASHED, SQUASHED, WIN
from retrospeedlab.games.milkhop.epilogue import CLIMB, HOMECOMING
from retrospeedlab.games.milkhop.epilogue import OUTRO as OUTRO_SCENES
from retrospeedlab.games.milkhop.layout import DEATH, LIVES, MODE, MODE_TIMER
from retrospeedlab.games.milkhop.tuning import LOST_FRAMES
from tests.games.milkhop.helpers import NOTHING, booted, full_run, press, sink

BUSY_SCREEN_COLORS = 8
TITLE_WAIT = 30
MISHAP_FRAME = 600


def busy(ram: bytes) -> bool:
    cartridge.draw(ram)
    screen = HEADLESS.screen()
    return screen.shape == (240, 256, 3) and len(np.unique(screen.reshape(-1, 3), axis=0)) >= BUSY_SCREEN_COLORS


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def test_the_finale_and_the_win_screen_draw(console: None) -> None:
    ram = bytearray(full_run()[-1])
    while ram[MODE] != WIN:
        assert busy(bytes(ram))
        cartridge.step(ram, NOTHING)
    assert busy(bytes(ram))


def test_endless_and_its_game_over_draw(console: None) -> None:
    ram = booted(True)
    press(ram, "", TITLE_WAIT)
    press(ram, "SELECT", 1)
    assert busy(bytes(ram))
    ram[LIVES] = 1
    sink(ram)
    press(ram, "", ram[MODE_TIMER])
    assert ram[MODE] == OVER and busy(bytes(ram))


def test_every_mishap_and_the_spilled_crate_draw(console: None) -> None:
    ram = bytearray(full_run()[MISHAP_FRAME])
    for cause in (SQUASHED, SPLASHED, DRIFTED):
        ram[MODE], ram[MODE_TIMER], ram[DEATH] = LOST, LOST_FRAMES // 2, cause
        assert busy(bytes(ram))
    ram[MODE] = SPILL
    assert busy(bytes(ram))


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


def test_the_outro_falls_quiet_until_the_empty_bottles_clink_milas_tune(console: None) -> None:
    opens = {
        shot: sum(each.frames for each in OUTRO_SCENES.shots[:index]) for index, shot in enumerate(OUTRO_SCENES.shots)
    }
    played = outro_music()

    assert min(played) == opens[CLIMB]
    assert played[opens[CLIMB]] == {(0, MOTIF_SOUND)}
    assert played[opens[HOMECOMING]] == {(channel, FANFARE_BASE + channel) for channel in range(VOICES)}
