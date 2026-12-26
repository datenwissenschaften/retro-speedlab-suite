from retrospeedlab.games.windrung.art import Rows

BRISA_HEAD: Rows = (
    "....nnnn....",
    "...neeeen...",
    "..neeeeeen..",
    "..nopopeeen.",
    "..nddffffdn.",
    "..ndfnffnfn.",
    "...nffrffn..",
)
BRISA_TORSO: Rows = (
    "..nrrrrrrnrr",
    ".neerrreeenr",
    ".neeeyeeeen.",
    ".nfeeyeeefn.",
    "..neeeeeen..",
)
BRISA_WAVE_TORSO: Rows = (
    "..nrrrrrrnfn",
    ".neerrreeenn",
    ".neeeyeeeen.",
    ".nfeeyeeen..",
    "..neeeeeen..",
)
LEGS_STAND: Rows = (
    "..nssssssn..",
    "..nssnnssn..",
    "..nsn..nsn..",
    "..nsn..nsn..",
    ".nnnn..nnnn.",
)
LEGS_STEP: Rows = (
    "..nssssssn..",
    "..nssnnssn..",
    ".nsn....nsn.",
    ".nsn....nsn.",
    "nnnn....nnnn",
)
BRISA: Rows = BRISA_HEAD + BRISA_TORSO + LEGS_STAND
BRISA_STEP: Rows = BRISA_HEAD + BRISA_TORSO + LEGS_STEP
BRISA_WAVE: Rows = BRISA_HEAD + BRISA_WAVE_TORSO + LEGS_STAND

NINA_FACE: Rows = (
    "...nnnn...",
    "..ndddrn..",
    ".nddddrrn.",
    ".nddffddn.",
    ".ndnffndn.",
    "..nffrfn..",
)
NINA_BOWED: Rows = (
    "..........",
    "..........",
    "...nnnn...",
    "..ndddrn..",
    ".nddddrrn.",
    ".nddddddn.",
)
NINA_DRESS: Rows = (
    "..nkkkkn..",
    ".nkkkkkkn.",
    "nfkkkkkkfn",
    ".nkkkkkkn.",
    "nkkkkkkkkn",
    ".nnnnnnnn.",
    "..nf..fn..",
    "..nf..fn..",
    ".nnn..nnn.",
)
NINA: Rows = NINA_FACE + NINA_DRESS
NINA_BOW: Rows = NINA_BOWED + NINA_DRESS
