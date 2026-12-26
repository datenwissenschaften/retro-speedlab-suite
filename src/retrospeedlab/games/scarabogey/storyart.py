from retrospeedlab.games.scarabogey.art import Rows

GRAN_TOP: Rows = (
    ".........ww.....",
    "........wwww....",
    "........nwwwn...",
    "....nnnnnwwwwn..",
    "..nnzzzznyyyyyn.",
)
GRAN_BODY: Rows = (
    "nrrrrrrrrrnnnn..",
    "nzrzzrzzrzzzn...",
    ".nzzzzzzzzzzn...",
    "..nnnnnnnnnn....",
    "..n.n..n..n.n...",
    ".n..n...n..n.n..",
)
GRAN: Rows = (*GRAN_TOP, ".nzzwwzznykwkyn.", "nzzwwzzzznyyyyn.", *GRAN_BODY)
GRAN_GLAD: Rows = (*GRAN_TOP, ".nzzwwzznyknkyn.", "nzzwwzzzznyryyn.", *GRAN_BODY)
GRAN_SAD: Rows = (*GRAN_TOP, ".nzzwwzznyyyyyn.", "nzzwwzzzznkwkyn.", *GRAN_BODY)

LADYBIRD: Rows = (
    ".....nnnnnn.....",
    "...nnrrrrrrnn...",
    "..nrrnnrrrrrrn..",
    ".nnrrnnrrrnnrrn.",
    "nwnnrrrrrrnnrrn.",
    "nnnnrrrnnrrrrrn.",
    ".nnnrrrnnrrrrn..",
    "..nnnnnnnnnnnn..",
    "..n.n..n..n.n...",
    ".n..n...n..n..n.",
)
LADYBIRD_HA: Rows = (
    "nwn..nnnnnn.....",
    "nrnnnrrrrrrnn...",
    ".nnrrnnrrrrrrn..",
    ".nnrrnnrrrnnrrn.",
    "..nnrrrrrrnnrrn.",
    "..nnrrrnnrrrrrn.",
    "..nnrrrnnrrrrn..",
    "..nnnnnnnnnnnn..",
    "..n.n..n..n.n...",
    ".n..n...n..n..n.",
)
SNAIL: Rows = (
    "...........n.n..",
    "....nnnnn..n.n..",
    "..nnbyyybnnwnwn.",
    ".nbyynnnyybnann.",
    ".nbynbbbnybnaan.",
    "nbynbyybnybnaan.",
    "nbynbynbnybnaan.",
    "nbyynnbnyybnaan.",
    ".nbyyyyyybnaaan.",
    "nnnnnnnnnnnaaaan",
    "naaaaaaaaaaaaaan",
    ".nnnnnnnnnnnnnn.",
)
KAZOO: Rows = (
    "...nnnnnnn..",
    ".nnrrrrrrryn",
    "nwwrrnnrrryn",
    ".nnrrrrrrryn",
    "...nnnnnnn..",
)
