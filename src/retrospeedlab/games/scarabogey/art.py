Rows = tuple[str, ...]

HEAD: Rows = (
    "..........yy....",
    "...........y....",
    "........nnrrn...",
    "....nnnnnrrrrn..",
)
WINGS: Rows = (
    "w.........yy....",
    "ww.........y....",
    "www.....nnrrn...",
    "wwwwnnnnnrrrrn..",
)
SHELL: Rows = (
    "..nnttttnyyyyyn.",
    ".nttkkttnywnyyn.",
    "nttkkttttnyyyyn.",
    "ntttttttttnnnn..",
    "ntttttttttttn...",
    ".nttttttttttn...",
    "..nnnnnnnnnn....",
)
STRIDE_A: Rows = (
    "..n.n..n..n.n...",
    ".n..n...n..n.n..",
)
STRIDE_B: Rows = (
    "...n.n..n.n..n..",
    "..n...n..n...n..",
)
KESSA_A: Rows = HEAD + SHELL + STRIDE_A
KESSA_B: Rows = HEAD + SHELL + STRIDE_B
KESSA_HOP: Rows = WINGS + SHELL + ("..n.n.....n.n...", "................")

PORTRAIT: Rows = (
    "...y........y...",
    "....y......y....",
    ".....rrrrrr.....",
    "....rrrrrrrrrr..",
    "....nyyyyyyn....",
    "...nywnyywnyn...",
    "...nyyyyyyyyn...",
    "....nnyyyynn....",
    "...nktttyttttn..",
    "n.nkkttyyttttn.n",
    ".nnkttttyttttnn.",
    "n.nttttyyttttn.n",
    ".nntttttyttttn..",
    "n..nttttytttn..n",
    "....nnnnnnnn....",
    "...n..n..n..n...",
)

TROPHY: Rows = (
    "......wwww......",
    ".....wwkkww.....",
    "......wwww......",
    "..yyyyyyyyyyyy..",
    ".y.yyyyyyyyyy.y.",
    ".y.yywyyyyyyy.y.",
    "..yyywyyyyyyyy..",
    "....yyyyyyyy....",
    ".....yyyyyy.....",
    "......yyyy......",
    ".......yy.......",
    ".......yy.......",
    "......yyyy......",
    ".....bbbbbb.....",
    "....bbbbbbbb....",
    "....bbbbbbbb....",
)

DAISY: Rows = (
    ".w.",
    "wyw",
    ".w.",
)
ROSEBUD: Rows = (
    ".r.",
    "rrr",
    ".l.",
)
