from retrospeedlab.games.shared.cutscene import CaptionInk
from retrospeedlab.games.tiltknight import codes
from retrospeedlab.games.tiltknight.epilogue import OUTRO
from retrospeedlab.games.tiltknight.palette import GOLD, INK, MIST, NIGHT, WHITE
from retrospeedlab.games.tiltknight.prologue import INTRO
from retrospeedlab.games.tiltknight.sheet import FONT

CAPTION_INK = CaptionInk(FONT, WHITE, NIGHT, INK, GOLD, MIST)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
