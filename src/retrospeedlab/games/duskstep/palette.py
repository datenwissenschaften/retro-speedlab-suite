PALETTE = (
    0x0B0C18,
    0x1C2350,
    0x4A3672,
    0xC9D6F2,
    0x7CC6EA,
    0xFFD86E,
    0xB8553A,
    0x6C2C3A,
    0x5A5C70,
    0xA3A1B2,
    0xEE7A26,
    0xF8F1DE,
    0x5DA05B,
    0x8C5A33,
    0x2F6B7A,
    0xE65877,
)

INK, NIGHT, DUSK, MOON, SKY, SUN, BRICK, ROOF, STONE, COBBLE, FOX, CREAM, LEAF, WOOD, TEAL, ROSE = range(16)
CLEAR_KEY = INK

LEGEND = {
    ".": INK,
    "n": NIGHT,
    "d": DUSK,
    "m": MOON,
    "s": SKY,
    "y": SUN,
    "b": BRICK,
    "r": ROOF,
    "g": STONE,
    "c": COBBLE,
    "o": FOX,
    "w": CREAM,
    "l": LEAF,
    "p": WOOD,
    "t": TEAL,
    "x": ROSE,
}

MIDNIGHT_SHADES = {BRICK: TEAL, ROOF: NIGHT, COBBLE: STONE, CREAM: MOON, SKY: SUN}
