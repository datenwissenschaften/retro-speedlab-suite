from retrospeedlab.games.fusehop import codes
from retrospeedlab.games.fusehop.epilogue import OUTRO
from retrospeedlab.games.fusehop.palette import CREAM, DEEP, INK, OCHRE, STONE
from retrospeedlab.games.fusehop.prologue import INTRO
from retrospeedlab.games.fusehop.sheet import FONT
from retrospeedlab.games.shared.cutscene import CaptionInk

CAPTION_INK = CaptionInk(FONT, CREAM, DEEP, INK, OCHRE, STONE)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
