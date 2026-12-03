from dataclasses import dataclass

PALETTE = (
    0x0D0E14,
    0x1E2238,
    0x3B4362,
    0x6C7A96,
    0xB4C0D0,
    0xF4F1E8,
    0xA8432E,
    0xE0A93A,
    0xF2C29A,
    0x8A5A34,
    0x4E3222,
    0x1F6F8B,
    0x7FD3D8,
    0x3E8E4E,
    0xE5677A,
    0x6A3F86,
)

INK, NIGHT, SLATE, STEEL, FOG, WHITE, RUST, BRASS, PEACH, WOOD, BARK, SEA, FOAM, KELP, CORAL, PLUM = range(16)
CLEAR_KEY = INK

LEGEND = {
    ".": INK,
    "n": NIGHT,
    "s": SLATE,
    "t": STEEL,
    "f": FOG,
    "w": WHITE,
    "r": RUST,
    "b": BRASS,
    "p": PEACH,
    "o": WOOD,
    "k": BARK,
    "e": SEA,
    "a": FOAM,
    "g": KELP,
    "c": CORAL,
    "v": PLUM,
}


@dataclass(slots=True, frozen=True)
class Theme:
    sky: int
    haze: int
    building: int
    trim: int
    window: int
    dock: int
    seam: int
    boss_tint: int


THEMES = (
    Theme(CORAL, PEACH, PLUM, NIGHT, BRASS, WOOD, BARK, RUST),
    Theme(FOAM, WHITE, RUST, BARK, BRASS, WOOD, BARK, CORAL),
    Theme(FOAM, FOG, SEA, NIGHT, WHITE, STEEL, SLATE, KELP),
    Theme(BRASS, CORAL, SLATE, NIGHT, BRASS, STEEL, SLATE, RUST),
    Theme(NIGHT, PLUM, SLATE, INK, BRASS, BARK, INK, PLUM),
    Theme(SLATE, STEEL, NIGHT, INK, FOAM, WOOD, BARK, NIGHT),
)
