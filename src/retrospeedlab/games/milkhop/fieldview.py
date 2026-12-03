from dataclasses import dataclass

import pyxel

from retrospeedlab.games.milkhop.codes import BARGE, BIKE, BRIDGE, CART, DECK, PATH, PUNT, QUAY, ROAD, SWAN, TRAM
from retrospeedlab.games.milkhop.draw import facing, sprite, upside_down, water
from retrospeedlab.games.milkhop.lanes import District, Lane
from retrospeedlab.games.milkhop.palette import MUSTARD, NIGHT, PLANK, ROSE
from retrospeedlab.games.milkhop.traffic import lane_spans, raised_at, ringing_at
from retrospeedlab.games.milkhop.tuning import COLUMNS, NORTH_QUAY, ROWS, SCREEN_WIDTH, SUBPIXELS, TILE

GROUND = {QUAY: "Quay", PATH: "Towpath", ROAD: "Road"}
THINGS = {TRAM: "Tram", CART: "Cheese cart", BIKE: "Goat", SWAN: "Swan", BARGE: "Barge", PUNT: "Punt"}
BRIDGE_DRIFT = 8
SWAN_BOB = 12
BELL_BLINK = 6
LEAF_WIDTH = 6
LEAF_RISE = 8
MARK_GAP = 4


@dataclass(slots=True, frozen=True)
class Street:
    district: District
    offsets: tuple[int, ...]
    clock: int
    reversed: bool
    top: int
    door: tuple[int, int] | None


def row_top(street: Street, row: int) -> int:
    return street.top + row * TILE


def heading_left(street: Street, lane: Lane) -> bool:
    return (lane.speed < 0) != street.reversed


def draw_ground(street: Street, row: int) -> None:
    lane, y = street.district.lanes[row], row_top(street, row)
    if lane.kind in GROUND:
        for column in range(COLUMNS):
            sprite(GROUND[lane.kind], column * TILE, y)
        return
    drift = street.clock // BRIDGE_DRIFT if lane.kind == BRIDGE else street.offsets[row] // SUBPIXELS
    water(y, TILE, drift)


def quay_doors(street: Street, row: int) -> set[int]:
    parity = 0 if row == NORTH_QUAY else 1
    return {column for index, column in enumerate(street.district.orders) if index % 2 == parity}


def draw_doors(street: Street, row: int, frame: int) -> None:
    y = row_top(street, row)
    for column in quay_doors(street, row):
        (sprite if row == NORTH_QUAY else upside_down)("Door", column * TILE, y)
    if street.door is None or street.door[0] != row:
        return
    x = street.door[1] * TILE
    pyxel.rectb(x, y, TILE, TILE, MUSTARD if frame // 8 % 2 else ROSE)
    lift = frame // 10 % 2
    sprite("Bottle", x + 4, y + 4 - lift)


def draw_deck(street: Street, lane: Lane, left: int, length: int, y: int, frame: int) -> None:
    if raised_at(lane, street.clock):
        for x in range(left, left + length, MARK_GAP):
            pyxel.pset(x, y + 1, MUSTARD)
            pyxel.pset(x, y + TILE - 2, MUSTARD)
        for x in (left, left + length - LEAF_WIDTH):
            pyxel.rect(x, y - LEAF_RISE, LEAF_WIDTH, TILE + LEAF_RISE, PLANK)
            pyxel.rectb(x, y - LEAF_RISE, LEAF_WIDTH, TILE + LEAF_RISE, NIGHT)
        return
    for x in range(left, left + length, TILE):
        sprite("Deck", x, y)
    if ringing_at(lane, street.clock) and frame // BELL_BLINK % 2:
        pyxel.rectb(left, y, length, TILE, MUSTARD)


def draw_things(street: Street, row: int, frame: int) -> None:
    lane, y = street.district.lanes[row], row_top(street, row)
    left_bound = heading_left(street, lane)
    for left, length, kind in lane_spans(lane, street.offsets[row] // SUBPIXELS):
        if left >= SCREEN_WIDTH or left + length <= 0:
            continue
        if kind == DECK:
            draw_deck(street, lane, left, length, y, frame)
            continue
        bob = (frame // SWAN_BOB + left // TILE) % 2 if kind == SWAN else 0
        facing(THINGS[kind], left, y - bob, left_bound)


def draw_street(street: Street, frame: int) -> None:
    for row in range(ROWS):
        draw_ground(street, row)
        if street.district.lanes[row].kind == QUAY:
            draw_doors(street, row, frame)
    for row in range(ROWS):
        draw_things(street, row, frame)
