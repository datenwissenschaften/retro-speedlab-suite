from retrospeedlab.games.embercairn import codes
from retrospeedlab.games.embercairn.epilogue import OUTRO
from retrospeedlab.games.embercairn.palette import BONE, EMBER, INK, NIGHT, SLATE
from retrospeedlab.games.embercairn.prologue import INTRO
from retrospeedlab.games.embercairn.sheet import FONT
from retrospeedlab.games.shared.cutscene import CaptionInk

CAPTION_INK = CaptionInk(FONT, BONE, NIGHT, INK, EMBER, SLATE)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
