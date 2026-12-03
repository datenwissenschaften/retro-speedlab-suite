PALETTE = (
    0x0B0A14,
    0x1C1A2E,
    0x2E2A44,
    0x4A4560,
    0x7A7390,
    0x6B3F22,
    0xA8693A,
    0xC8552E,
    0xE8A33C,
    0xF6E8C8,
    0x1E8C8C,
    0x7FE0C0,
    0xB02A2A,
    0x4A7FD0,
    0xA6D8F8,
    0x5E9E3A,
)

INK, DEEP, SHADOW, ROCKY, STONE, TIMBER, PLANK, CLAY, OCHRE, CREAM, TEAL, MINT, RUST, SKY, ICE, MOSS = range(16)
CLEAR_KEY = INK

LEGEND = {
    ".": INK,
    "d": DEEP,
    "s": SHADOW,
    "r": ROCKY,
    "t": STONE,
    "b": TIMBER,
    "p": PLANK,
    "c": CLAY,
    "o": OCHRE,
    "w": CREAM,
    "e": TEAL,
    "m": MINT,
    "x": RUST,
    "k": SKY,
    "i": ICE,
    "g": MOSS,
}

ROCK_TINTS = (
    (ROCKY, STONE),
    (SHADOW, ICE),
    (TIMBER, OCHRE),
    (SHADOW, MOSS),
    (TEAL, MINT),
    (RUST, CLAY),
)
