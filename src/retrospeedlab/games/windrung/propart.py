from retrospeedlab.games.windrung.art import Rows

MOON_TOP: Rows = (
    ".....nnnnnn.....",
    "...nnyyyyyynn...",
    "..nyyoyyyyyyyn..",
    ".nyyyddddddyyyn.",
    ".nyoddddddddoyn.",
    "nyyyydffffdyyyyn",
    "nyyoyfnffnfyyyyn",
    "nyyyyffrrffyyoyn",
    ".nyyyyffffyyyyn.",
)
MOON_ARMS_OUT: Rows = ("nfnyyoyyyyyyynfn", ".nyyyyyyyoyyyyn.")
MOON_ARMS_UP: Rows = (".nyyyoyyyyyyyyn.", "nfyyyyyyyoyyyyfn")
MOON_BOTTOM: Rows = (
    "..nyyyyyyyyyyn..",
    "...nnyyyyyynn...",
    ".....nnnnnn.....",
    ".....nsnnsn.....",
    ".....nsn.nsn....",
    "....nnnn.nnnn...",
)
NINA_MOON: Rows = MOON_TOP + MOON_ARMS_OUT + MOON_BOTTOM
NINA_MOON_UP: Rows = MOON_TOP + MOON_ARMS_UP + MOON_BOTTOM

HARP: Rows = (
    "n.....n",
    "onnnnno",
    "ow.w.wo",
    "ow.w.wo",
    "ow.w.wo",
    ".ownwo.",
    "..ooo..",
    "...n...",
)
