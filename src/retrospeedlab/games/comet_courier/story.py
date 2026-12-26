from retrospeedlab.games.comet_courier import codes
from retrospeedlab.games.comet_courier.epilogue import OUTRO
from retrospeedlab.games.comet_courier.palette import BLACK, DUSK, GOLD, SLATE, WHITE
from retrospeedlab.games.comet_courier.prologue import INTRO
from retrospeedlab.games.comet_courier.sheet import FONT
from retrospeedlab.games.shared.cutscene import CaptionInk

CAPTION_INK = CaptionInk(FONT, WHITE, DUSK, BLACK, GOLD, SLATE)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
