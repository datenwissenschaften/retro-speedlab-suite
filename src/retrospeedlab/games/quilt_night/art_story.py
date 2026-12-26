from retrospeedlab.games.quilt_night.art import Rows

GRAN_HAIR: Rows = (
    ".....vvvv.....",
    "....vvvvvv....",
    "...vvwwwwvv...",
)
GRAN_BODY: Rows = (
    "....uuuuuu....",
    "...uuuuuuuu...",
    "..uuuuuuuuuu..",
    "..uwuuuuuuwu..",
    "..uuuuuuuuuu..",
    "..uuuuuuuuuu..",
    "..uuuuuuuuuu..",
    "...uu....uu...",
    "...uu....uu...",
    "...bb....bb...",
    "..bbb....bbb..",
)
GRAN_ASLEEP: Rows = (
    *GRAN_HAIR,
    "...vwwwwwwv...",
    "...vnnwwnnv...",
    "....wwwwww....",
    "....wwwwww....",
    *GRAN_BODY,
)
GRAN_FROWN: Rows = (
    *GRAN_HAIR,
    "...vnwwwwnv...",
    "...vnnwwnnv...",
    "....wwwwww....",
    "....wnnnnw....",
    *GRAN_BODY,
)
GRAN_AWAKE: Rows = (
    *GRAN_HAIR,
    "...vwwwwwwv...",
    "...vwnwwnwv...",
    "....wwwwww....",
    "....wwppww....",
    *GRAN_BODY,
)
GRAN_LAUGH: Rows = (
    *GRAN_HAIR,
    "...vwwwwwwv...",
    "...vnnwwnnv...",
    "....wwwwww....",
    "....wrrrrw....",
    *GRAN_BODY,
)
BODKIN: Rows = (
    ".vvv.",
    "v...v",
    "v...v",
    "v...v",
    ".vvv.",
    ".vmv.",
    ".vmv.",
    ".vmv.",
    ".vmv.",
    ".vmv.",
    ".vmv.",
    ".vmv.",
    "..vm.",
    "..vm.",
    "..v..",
    "..m..",
)
CLEM: Rows = (
    "..wwww..",
    ".wwwwww.",
    ".wnwwnw.",
    ".wwwwww.",
    ".wwppww.",
    "..wwww..",
)
CUCKOO: Rows = (
    "..oo...",
    ".oono..",
    "ooooooy",
    ".ooooo.",
    "..oo...",
    "...b...",
)
