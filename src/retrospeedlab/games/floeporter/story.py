from retrospeedlab.games.floeporter import codes
from retrospeedlab.games.floeporter.epilogue import OUTRO
from retrospeedlab.games.floeporter.palette import INK, NIGHT, ROPE, SLATE, WHITE
from retrospeedlab.games.floeporter.prologue import INTRO
from retrospeedlab.games.floeporter.sheet import FONT
from retrospeedlab.games.shared.cutscene import CaptionInk

CAPTION_INK = CaptionInk(FONT, WHITE, NIGHT, INK, ROPE, SLATE)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
