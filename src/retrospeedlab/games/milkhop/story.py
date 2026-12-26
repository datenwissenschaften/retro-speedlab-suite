from retrospeedlab.games.milkhop import codes
from retrospeedlab.games.milkhop.epilogue import OUTRO
from retrospeedlab.games.milkhop.palette import INK, MILK, MUSTARD, NIGHT, STONE
from retrospeedlab.games.milkhop.prologue import INTRO
from retrospeedlab.games.milkhop.sheet import FONT
from retrospeedlab.games.shared.cutscene import CaptionInk

CAPTION_INK = CaptionInk(FONT, MILK, NIGHT, INK, MUSTARD, STONE)

CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
