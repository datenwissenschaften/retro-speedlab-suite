from retrospeedlab.games.keytooth import codes
from retrospeedlab.games.keytooth.epilogue import OUTRO
from retrospeedlab.games.keytooth.palette import BONE, DUSK, GOLD, INK, STONE
from retrospeedlab.games.keytooth.prologue import INTRO
from retrospeedlab.games.keytooth.sheet import FONT
from retrospeedlab.games.shared.cutscene import CaptionInk

CAPTION_INK = CaptionInk(FONT, BONE, DUSK, INK, GOLD, STONE)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
