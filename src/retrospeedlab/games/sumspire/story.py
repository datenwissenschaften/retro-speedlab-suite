from retrospeedlab.games.shared.cutscene import CaptionInk
from retrospeedlab.games.sumspire import codes
from retrospeedlab.games.sumspire.epilogue import OUTRO
from retrospeedlab.games.sumspire.palette import DUSK, GOLD, INK, STONE, WHITE
from retrospeedlab.games.sumspire.prologue import INTRO
from retrospeedlab.games.sumspire.sheet import FONT

CAPTION_INK = CaptionInk(FONT, WHITE, DUSK, INK, GOLD, STONE)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
