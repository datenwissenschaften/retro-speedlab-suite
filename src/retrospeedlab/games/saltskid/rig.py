from dataclasses import dataclass

import pyxel

from retrospeedlab.games.saltskid.cast import PROP, blit
from retrospeedlab.games.saltskid.palette import CREAM, GOLD, NIGHT, RED, ROSE, SALT, SKY, SLATE, TEAL, UMBER

SHIRTS = (RED, SKY, GOLD, TEAL, ROSE, CREAM)
STITCH_EVERY = 3


@dataclass(slots=True, frozen=True)
class Sail:
    mast: int
    top: int
    foot: int
    reach: int
    bulge: int


def sail_edge(sail: Sail, y: int) -> int:
    height = sail.foot - sail.top
    spread = sail.reach * (y - sail.top) // height
    return sail.mast + spread + round(pyxel.sin(180 * (y - sail.top) / height) * sail.bulge)


def patched(sail: Sail, patches: int) -> None:
    height = sail.foot - sail.top
    for y in range(sail.top, sail.foot):
        band = (y - sail.top) * len(SHIRTS) // height
        if band < patches:
            pyxel.line(sail.mast, y, sail_edge(sail, y), y, SHIRTS[band])
    for band in range(1, min(patches + 1, len(SHIRTS))):
        y = sail.top + band * height // len(SHIRTS)
        edge = sail_edge(sail, y)
        for x in range(min(sail.mast, edge), max(sail.mast, edge), STITCH_EVERY):
            pyxel.pset(x, y, NIGHT)
    for button in range(3):
        y = sail.top + height * 3 // 12 + button * 3
        pyxel.pset(sail.mast + (sail_edge(sail, y) - sail.mast) // 3, y, SALT)
    pyxel.line(sail.mast, sail.top - 2, sail.mast, sail.foot + 2, UMBER)


def plain(sail: Sail, color: int, stripe: int) -> None:
    height = sail.foot - sail.top
    for y in range(sail.top, sail.foot):
        pyxel.line(sail.mast, y, sail_edge(sail, y), y, stripe if (y - sail.top) * 5 // height == 3 else color)
    pyxel.line(sail.mast, sail.top - 2, sail.mast, sail.foot + 2, UMBER)


def yacht(x: int, ground: int, length: int, hull: tuple[int, int], pilot: str, flip: bool) -> None:
    ahead = -1 if flip else 1
    nose, tail = x + ahead * length, x - ahead * length
    if pilot:
        blit(pilot, x - ahead * length // 3, ground - 8, flip, PROP)
    pyxel.line(tail, ground, nose, ground, SLATE)
    for strut in (tail + ahead * 4, x + ahead * length // 2):
        pyxel.line(strut, ground - 1, strut, ground - 5, NIGHT)
    pyxel.rect(min(x, tail), ground - 11, length, 6, hull[0])
    pyxel.tri(x, ground - 11, x, ground - 6, nose, ground - 7, hull[0])
    pyxel.line(tail, ground - 11, nose - ahead * 6, ground - 9, hull[1])


def finish_post(x: int, top: int, ground: int) -> None:
    pyxel.rect(x - 1, top, 3, ground - top, NIGHT)
    for row in range(4):
        for column in range(4):
            pyxel.rect(x + 2 + column * 4, top + row * 4, 4, 4, (SALT, NIGHT)[(row + column) % 2])
    pyxel.line(x + 2, top, x + 17, top, GOLD)
