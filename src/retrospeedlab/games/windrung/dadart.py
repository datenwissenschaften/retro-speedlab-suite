from retrospeedlab.games.windrung.art import Rows

HAT: Rows = (
    "...nnnnnn...",
    "..noooooon..",
    ".nooooooooon",
)
FACE_AHEAD: Rows = (
    "..neeffffen.",
    "..nefnffnfn.",
    "..nefffffen.",
    "..neeerreen.",
    "...neeeeen..",
)
FACE_DOWN: Rows = (
    "..neeffffen.",
    "..nefffffen.",
    "..nefnffnfn.",
    "..neeeeeeen.",
    "...neeeeen..",
)
FACE_LAUGH: Rows = (
    "..neeffffen.",
    "..nennffnen.",
    "..nefffffen.",
    "..neennneen.",
    "...neerren..",
)
COAT: Rows = (
    "..noooooon..",
    ".noooyyooon.",
    "noooooyoooon",
    "nfooooyooofn",
    ".nooooyooon.",
    ".nooooyooon.",
)
COAT_HOLDING: Rows = (
    "..noooooon..",
    ".noooyyooon.",
    "noooffffooon",
    ".noooyoooon.",
    ".nooooyooon.",
    ".nooooyooon.",
)
COAT_CHEER: Rows = (
    "fn.nooooon.f",
    "nfnooyyoonfn",
    ".noooooyoon.",
    ".noooooyoon.",
    ".nooooyooon.",
    ".nooooyooon.",
)
BOOTS: Rows = (
    ".nnnnnnnnnn.",
    "..nssnnssn..",
    "..nsn..nsn..",
    "..nsn..nsn..",
    ".nnnn..nnnn.",
)
DAD: Rows = HAT + FACE_AHEAD + COAT + BOOTS
DAD_PHOTO: Rows = HAT + FACE_DOWN + COAT_HOLDING + BOOTS
DAD_LAUGH: Rows = HAT + FACE_LAUGH + COAT_CHEER + BOOTS
DAD_SIT: Rows = HAT + FACE_DOWN + COAT_HOLDING[:4] + (".nnnnnnnnnn.", "..nssnnssn..", ".nnnn..nnnn.")
