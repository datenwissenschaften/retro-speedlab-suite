from retrospeedlab.games.sluicewell.art import Rows

KETTLE: Rows = (
    "....nnnnnnnn....",
    "...n........n...",
    "...n..nyyn..n...",
    "..nnnnnnnnnnnn..",
    "nn.noyyoooooon..",
    "nyn.noywoooooon.",
    ".nynnoyoooooooon",
    "..nyooyoooooooon",
    "...nooooooooooon",
    "....nooooooookn.",
    ".....nnnnnnnnn..",
)
KETTLE_SING: Rows = (KETTLE[0], KETTLE[1], "...n.nyyn...n...", "..n.nnnnnnnn.n..", *KETTLE[4:])
TIN: Rows = (".nnnnn.", "nyyyyyn", "nrrrrrn", "nryyyrn", "nrynyrn", "nryyyrn", "nrrrrrn", ".nnnnn.")
NOTE: Rows = ("...nn...", "...nyn..", "...nyyn.", "...ny.n.", ".nnny...", "nyyyn...", "nyyn....", ".nn.....")
