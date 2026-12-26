from retrospeedlab.games.goose_joust import codes
from retrospeedlab.games.goose_joust.epilogue import OUTRO
from retrospeedlab.games.goose_joust.palette import GOLD, INK, NIGHT, STONE, WHITE
from retrospeedlab.games.goose_joust.prologue import INTRO
from retrospeedlab.games.goose_joust.sheet import FONT
from retrospeedlab.games.shared.cutscene import CaptionInk

CAPTION_INK = CaptionInk(FONT, WHITE, NIGHT, INK, GOLD, STONE)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
