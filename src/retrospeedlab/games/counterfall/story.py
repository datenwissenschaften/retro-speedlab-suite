from retrospeedlab.games.counterfall import codes
from retrospeedlab.games.counterfall.epilogue import OUTRO
from retrospeedlab.games.counterfall.palette import BONE, GOLD, INK, NIGHT, STEEL
from retrospeedlab.games.counterfall.prologue import INTRO
from retrospeedlab.games.counterfall.sheet import FONT
from retrospeedlab.games.shared.cutscene import CaptionInk

CAPTION_INK = CaptionInk(FONT, BONE, NIGHT, INK, GOLD, STEEL)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
