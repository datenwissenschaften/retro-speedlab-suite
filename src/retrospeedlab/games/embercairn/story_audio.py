import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn import story
from retrospeedlab.games.embercairn.codes import OUTRO, STORY
from retrospeedlab.games.embercairn.epilogue import CALL, DAWN
from retrospeedlab.games.shared.cutscene import opens

MUSIC_CHANNELS = (0, 1, 2)
# The rest holds the ocarina back until Wick is at the door; it plays her title motif, warmer.
OCARINA = "T96 Q85 @0 V112 R4 L8 O5 E4 A B >C4 <B A G4 E D E4 A B >C4 D E4. R8 E2"
FANFARE = (
    "T132 Q90 @1 V80 O5 L8 E4 A B >C+4 <B A E4 A2",
    "T132 Q100 @0 V100 O2 L4 A E A E A2 R4",
    "T132 Q40 @3 V44 L8 [O2C O6C O5C O6C]3 O2C4",
)
CUE_OFFSET = {STORY: 0, OUTRO: len(story.INTRO.shots)}
OCARINA_OFFSET = CUE_OFFSET[OUTRO] + len(story.OUTRO.shots)
FANFARE_OFFSET = OCARINA_OFFSET + 1


def load_story_sounds(base: int) -> None:
    for mode, cutscene in story.CUTSCENES.items():
        for index, shot in enumerate(cutscene.shots):
            pyxel.sounds[base + CUE_OFFSET[mode] + index].mml(shot.cue)
    pyxel.sounds[base + OCARINA_OFFSET].mml(OCARINA)
    for channel, voice in zip(MUSIC_CHANNELS, FANFARE, strict=True):
        pyxel.sounds[base + FANFARE_OFFSET + channel].mml(voice)


def score(ram: bytes, base: int, effect_channel: int) -> None:
    mode = ram[at.MODE]
    if mode not in story.CUTSCENES or not opens(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER]):
        return
    pyxel.play(effect_channel, base + CUE_OFFSET[mode] + ram[at.SHOT])
    shot = story.CUTSCENES[mode].shots[ram[at.SHOT]]
    if shot == CALL:
        pyxel.play(MUSIC_CHANNELS[0], base + OCARINA_OFFSET)
    elif shot == DAWN:
        for channel in MUSIC_CHANNELS:
            pyxel.play(channel, base + FANFARE_OFFSET + channel)
