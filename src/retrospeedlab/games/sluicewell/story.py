from retrospeedlab.games.shared.cutscene import CaptionInk
from retrospeedlab.games.sluicewell import codes
from retrospeedlab.games.sluicewell.epilogue import OUTRO
from retrospeedlab.games.sluicewell.palette import FOAM, INK, SAND, SLATE, STEEL
from retrospeedlab.games.sluicewell.prologue import INTRO
from retrospeedlab.games.sluicewell.sheet import FONT

CAPTION_INK = CaptionInk(FONT, FOAM, SLATE, INK, SAND, STEEL)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
