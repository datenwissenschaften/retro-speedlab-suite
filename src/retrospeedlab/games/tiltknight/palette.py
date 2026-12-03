PALETTE = (
    0x0B0A12,
    0x1A1730,
    0x2E2B4A,
    0x57516F,
    0x9C95B3,
    0xF4EEDF,
    0xC8323C,
    0xEE8A30,
    0xF5CE52,
    0xA97A34,
    0x6B4428,
    0xC99B6B,
    0x3FA35A,
    0x9BE3A4,
    0x3C6FD0,
    0x8FC6F2,
)

INK, NIGHT, SLATE, STONE, MIST, WHITE, RED, ORANGE, GOLD, BRASS, BROWN, TAN, GREEN, MINT, BLUE, SKY = range(16)
CLEAR_KEY = INK

LEGEND = {
    ".": INK,
    "n": NIGHT,
    "s": SLATE,
    "o": STONE,
    "m": MIST,
    "w": WHITE,
    "r": RED,
    "a": ORANGE,
    "g": GOLD,
    "b": BRASS,
    "k": BROWN,
    "t": TAN,
    "e": GREEN,
    "i": MINT,
    "u": BLUE,
    "y": SKY,
}

FLOOR_TINTS = (
    (BROWN, NIGHT),
    (SLATE, NIGHT),
    (SLATE, STONE),
    (BROWN, BRASS),
    (NIGHT, BRASS),
    (NIGHT, BROWN),
    (NIGHT, SLATE),
)
