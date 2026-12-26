from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames
from retrospeedlab.games.zenith_rush import cartridge
from retrospeedlab.games.zenith_rush.audio import FANFARE_SOUND, MUSIC_CHANNELS, WHISTLE_SOUND
from retrospeedlab.games.zenith_rush.codes import OUTRO
from retrospeedlab.games.zenith_rush.epilogue import CRACKLE, HOMECOMING
from retrospeedlab.games.zenith_rush.epilogue import OUTRO as OUTRO_SCENES
from retrospeedlab.games.zenith_rush.layout import MODE

FULL_RUN = RUNS / "zenith_rush" / "full.route"


def outro_frames() -> list[bytes]:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(ram, buttons)
        if ram[MODE] == OUTRO:
            break
    frames: list[bytes] = []
    while ram[MODE] == OUTRO:
        frames.append(bytes(ram))
        cartridge.step(ram, buttons_of(""))
    return frames


def outro_music() -> dict[int, set[tuple[int, ...]]]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    sheet = CueSheet()
    with cued(sheet):
        for index, ram in enumerate(outro_frames()):
            sheet.frame = index
            cartridge.play_sound(ram)
    played: dict[int, set[tuple[int, ...]]] = {}
    for cue in sheet.cues:
        if cue.sequences and cue.channels & set(MUSIC_CHANNELS):
            played.setdefault(cue.frame, set()).add((min(cue.channels), *cue.sequences[0]))
    return played


def test_the_outro_falls_quiet_until_adas_whistle_plays_the_title_motif() -> None:
    opens = {
        shot: sum(each.frames for each in OUTRO_SCENES.shots[:index]) for index, shot in enumerate(OUTRO_SCENES.shots)
    }
    played = outro_music()

    assert min(played) == opens[CRACKLE]
    assert played[opens[CRACKLE]] == {(MUSIC_CHANNELS[0], WHISTLE_SOUND)}
    assert played[opens[HOMECOMING]] == {(channel, FANFARE_SOUND + channel) for channel in MUSIC_CHANNELS}
