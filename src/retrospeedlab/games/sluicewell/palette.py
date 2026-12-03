PALETTE = (
    0x0B0E17,
    0x18213A,
    0x2E3B5C,
    0x58688C,
    0xA3B4CF,
    0xF1F4EC,
    0xB04A3C,
    0xE3823B,
    0xF2CF66,
    0x7DB559,
    0x2F7048,
    0x1E5A86,
    0x3C9BD0,
    0x8BE3EE,
    0x8D5FAE,
    0x7A5334,
)

INK, NIGHT, SLATE, STEEL, MIST, FOAM, BRICK, RUST, SAND, MOSS, FERN, DEEP, RIVER, SPRAY, HEATHER, TIMBER = range(16)
CLEAR_KEY = INK

LEGEND = {
    ".": INK,
    "n": NIGHT,
    "s": SLATE,
    "t": STEEL,
    "m": MIST,
    "w": FOAM,
    "r": BRICK,
    "o": RUST,
    "y": SAND,
    "g": MOSS,
    "f": FERN,
    "d": DEEP,
    "b": RIVER,
    "c": SPRAY,
    "h": HEATHER,
    "k": TIMBER,
}

STONE_COLORS = (
    (SAND, FOAM, RUST),
    (MOSS, SAND, FERN),
    (MIST, FOAM, STEEL),
    (BRICK, RUST, TIMBER),
    (HEATHER, MIST, SLATE),
    (TIMBER, RUST, NIGHT),
    (STEEL, MIST, NIGHT),
)
