from retrospeedlab.games.shared.cutscene import CaptionInk
from retrospeedlab.games.zenith_rush import codes
from retrospeedlab.games.zenith_rush.epilogue import OUTRO
from retrospeedlab.games.zenith_rush.palette import CYAN, NAVY, STEEL, VOID, WHITE
from retrospeedlab.games.zenith_rush.prologue import INTRO
from retrospeedlab.games.zenith_rush.sheet import FONT

CAPTION_INK = CaptionInk(FONT, WHITE, NAVY, VOID, CYAN, STEEL)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
