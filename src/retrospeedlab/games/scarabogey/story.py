from retrospeedlab.games.scarabogey import codes
from retrospeedlab.games.scarabogey.epilogue import OUTRO
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD, INK, NIGHT, STONE
from retrospeedlab.games.scarabogey.prologue import INTRO
from retrospeedlab.games.scarabogey.sheet import FONT
from retrospeedlab.games.shared.cutscene import CaptionInk

CAPTION_INK = CaptionInk(FONT, CREAM, NIGHT, INK, GOLD, STONE)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
