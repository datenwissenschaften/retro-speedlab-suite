from collections.abc import Iterator

import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued
from retrospeedlab.games.counterfall import cartridge
from retrospeedlab.games.counterfall.audio import CHIMES_SLOT, FANFARE_BASE, VOICES
from retrospeedlab.games.counterfall.codes import OUTRO
from retrospeedlab.games.counterfall.epilogue import HOMECOMING, SINGING
from retrospeedlab.games.counterfall.layout import MODE
from retrospeedlab.games.counterfall.story import OUTRO as OUTRO_SCENES
from retrospeedlab.games.shared.pad import buttons_of
from tests.games.counterfall.helpers import FULL_RUN, replay

MUSIC_CHANNELS = set(range(VOICES))


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def outro_music() -> dict[int, set[tuple[int, ...]]]:
    sheet = CueSheet()
    frames = [ram for ram in replay(FULL_RUN) if ram[MODE] == OUTRO][:1]
    ram = bytearray(frames[0])
    while ram[MODE] == OUTRO:
        cartridge.step(ram, buttons_of(""))
        frames.append(bytes(ram))
    with cued(sheet):
        for index, ram in enumerate(frames):
            sheet.frame = index
            cartridge.play_sound(ram)
    played: dict[int, set[tuple[int, ...]]] = {}
    for cue in sheet.cues:
        if cue.sequences and cue.channels & MUSIC_CHANNELS:
            played.setdefault(cue.frame, set()).add((min(cue.channels), *cue.sequences[0]))
    return played


def test_the_outro_falls_quiet_until_the_mill_chimes_ring_kits_theme(console: None) -> None:
    opens = {
        shot: sum(each.frames for each in OUTRO_SCENES.shots[:index]) for index, shot in enumerate(OUTRO_SCENES.shots)
    }
    played = outro_music()

    assert min(played) == opens[SINGING]
    assert played[opens[SINGING]] == {(0, CHIMES_SLOT)}
    assert played[opens[HOMECOMING]] == {(channel, FANFARE_BASE + channel) for channel in MUSIC_CHANNELS}
