from retrospeedlab.games.quilt_night.cloth import Point, cloth_bits, flanks, heading_to, marked, store_bits
from retrospeedlab.games.quilt_night.codes import (
    BIG_SEW,
    CAUGHT,
    CAUGHT_BANNER,
    FEATHER,
    FLUFF,
    HALT,
    NOBODY,
    NOTHING_SEWN,
    QUEEN,
    SEW,
    SPARKLE,
    STAR,
    YANK,
)
from retrospeedlab.games.quilt_night.effects import banner, burst, flash, popup, shake, signal
from retrospeedlab.games.quilt_night.fliers import flier_spot, live_fliers
from retrospeedlab.games.quilt_night.layout import (
    CATCHES,
    CLOTH_BYTES,
    FLIER_KIND,
    FRESH,
    GAINED,
    NEEDLE_X,
    NEEDLE_Y,
    SEWN,
    STITCHES,
)
from retrospeedlab.games.quilt_night.pins import yank_pins
from retrospeedlab.games.quilt_night.stitch import drop_stitch, pixels, stitch_points
from retrospeedlab.games.quilt_night.tuning import BIG_SEW_CELLS, CELL, CELLS, COLUMNS, COUNT_LIMIT, ROWS, SHAKE_FRAMES
from retrospeedlab.games.shared.ram import set_word, word

Wall = tuple[int, int]
SPARKLE_EVERY = 3


def cell_index(cell: tuple[int, int]) -> int | None:
    column, row = cell
    return row * COLUMNS + column if 0 <= column < COLUMNS and 0 <= row < ROWS else None


def walls(points: list[Point]) -> set[Wall]:
    found: set[Wall] = set()
    for start, end in zip(points, points[1:]):
        first, second = (cell_index(cell) for cell in flanks(start, heading_to(start, end)))
        if first is not None and second is not None:
            found.add((min(first, second), max(first, second)))
    return found


def neighbors(index: int) -> list[int]:
    column, row = index % COLUMNS, index // COLUMNS
    around: list[int] = []
    if column > 0:
        around.append(index - 1)
    if column < COLUMNS - 1:
        around.append(index + 1)
    if row > 0:
        around.append(index - COLUMNS)
    if row < ROWS - 1:
        around.append(index + COLUMNS)
    return around


def pieces(bits: int, cut: set[Wall]) -> list[list[int]]:
    seen = bytearray(int(digit) for digit in reversed(format(bits, f"0{CELLS}b")))
    found: list[list[int]] = []
    for start in range(CELLS):
        if seen[start]:
            continue
        seen[start] = 1
        piece, frontier = [start], [start]
        while frontier:
            here = frontier.pop()
            for there in neighbors(here):
                if not seen[there] and (min(here, there), max(here, there)) not in cut:
                    seen[there] = 1
                    piece.append(there)
                    frontier.append(there)
        found.append(piece)
    return found


def queen_cells(ram: bytearray) -> set[int]:
    spots = [flier_spot(ram, base) for base in live_fliers(ram) if ram[base + FLIER_KIND] == QUEEN]
    return {y // CELL * COLUMNS + x // CELL for x, y in spots}


def kept_pieces(ram: bytearray, found: list[list[int]]) -> set[int]:
    if not found:
        return set()
    anchors = queen_cells(ram)
    kept = {number for number, piece in enumerate(found) if anchors.intersection(piece)}
    return kept | {max(range(len(found)), key=lambda index: len(found[index]))}


def sew_pieces(ram: bytearray, points: list[Point]) -> int:
    bits = cloth_bits(ram)
    found = pieces(bits, walls(points))
    kept = kept_pieces(ram, found)
    fresh = 0
    for number, piece in enumerate(found):
        if number not in kept:
            for index in piece:
                fresh |= 1 << index
    store_bits(ram, bits | fresh)
    ram[FRESH : FRESH + CLOTH_BYTES] = fresh.to_bytes(CLOTH_BYTES, "little")
    return fresh.bit_count()


def catch_fliers(ram: bytearray) -> None:
    for base in live_fliers(ram):
        x, y = flier_spot(ram, base)
        if not marked(ram, FRESH, x // CELL, y // CELL):
            continue
        ram[base + FLIER_KIND] = NOBODY
        set_word(ram, CATCHES, min(COUNT_LIMIT, word(ram, CATCHES) + 1))
        burst(ram, (x, y), FEATHER, 10, 3)
        burst(ram, (x, y), STAR, 6, 2)
        banner(ram, CAUGHT_BANNER)
        signal(ram, CAUGHT)


def celebrate(ram: bytearray, points: list[Point], gained: int) -> None:
    if not gained:
        signal(ram, NOTHING_SEWN)
        return
    flash(ram)
    for point in points[::SPARKLE_EVERY]:
        burst(ram, pixels(point), SPARKLE, 1, 1)
    popup(ram, ram[NEEDLE_X], ram[NEEDLE_Y])
    signal(ram, BIG_SEW if gained >= BIG_SEW_CELLS else SEW)
    if gained >= BIG_SEW_CELLS:
        shake(ram, SHAKE_FRAMES)
    for point in yank_pins(ram):
        burst(ram, pixels(point), FLUFF, 5, 2)
        signal(ram, YANK)


def close_stitch(ram: bytearray) -> None:
    points = stitch_points(ram)
    gained = sew_pieces(ram, points)
    set_word(ram, GAINED, gained)
    set_word(ram, SEWN, word(ram, SEWN) + gained)
    set_word(ram, STITCHES, min(COUNT_LIMIT, word(ram, STITCHES) + 1))
    drop_stitch(ram, HALT)
    celebrate(ram, points, gained)
    catch_fliers(ram)
