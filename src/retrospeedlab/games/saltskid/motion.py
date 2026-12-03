from retrospeedlab.games.saltskid.codes import JUMP, LAND, RAMP, ROCK, THUD
from retrospeedlab.games.saltskid.effects import shake, signal
from retrospeedlab.games.saltskid.geometry import Track, node
from retrospeedlab.games.saltskid.skiff import Skiff
from retrospeedlab.games.saltskid.terrain import Field, kind_at
from retrospeedlab.games.saltskid.trig import cosine, scaled, sine
from retrospeedlab.games.saltskid.tuning import (
    AIR_LIMIT,
    AIR_SHIFT,
    BUMP_FRAMES,
    NODE_UNITS,
    PROBE,
    RAMP_SPEED,
    ROCK_KEEP,
    SUBPIXELS,
)

TRACK_REACH = 2
KEEP_PARTS = 8
THUD_SHAKE = 6


def open_at(field: Field, x: int, y: int) -> bool:
    px, py = x // SUBPIXELS, y // SUBPIXELS
    corners = ((px - PROBE, py - PROBE), (px + PROBE, py - PROBE), (px - PROBE, py + PROBE), (px + PROBE, py + PROBE))
    return all(kind_at(field, cx, cy) != ROCK for cx, cy in corners)


def slide(skiff: Skiff, field: Field, x: int, y: int) -> None:
    if open_at(field, x, skiff.y):
        skiff.x = x
    elif open_at(field, skiff.x, y):
        skiff.y = y


def glide(ram: bytearray, skiff: Skiff, field: Field) -> None:
    x = skiff.x + scaled(cosine(skiff.travel), skiff.speed)
    y = skiff.y + scaled(sine(skiff.travel), skiff.speed)
    if open_at(field, x, y):
        skiff.x, skiff.y = x, y
        return
    slide(skiff, field, x, y)
    skiff.speed = skiff.speed * ROCK_KEEP // KEEP_PARTS
    if not skiff.bump:
        signal(ram, THUD)
        shake(ram, THUD_SHAKE)
        skiff.bump = BUMP_FRAMES


def leap(ram: bytearray, skiff: Skiff, kind: int) -> None:
    if skiff.air or kind != RAMP or skiff.speed < RAMP_SPEED:
        return
    skiff.air = skiff.air_total = min(AIR_LIMIT, skiff.speed >> AIR_SHIFT)
    signal(ram, JUMP)


def land(ram: bytearray, skiff: Skiff) -> None:
    if not skiff.air:
        return
    skiff.air -= 1
    if not skiff.air:
        signal(ram, LAND)


def fraction(track: Track, absolute: int, px: int, py: int) -> int:
    x0, y0 = node(track, absolute)
    x1, y1 = node(track, absolute + 1)
    dx, dy = x1 - x0, y1 - y0
    length = max(1, dx * dx + dy * dy)
    return max(0, min(NODE_UNITS - 1, ((px - x0) * dx + (py - y0) * dy) * NODE_UNITS // length))


def follow_track(skiff: Skiff, track: Track) -> None:
    px, py = skiff.px, skiff.py
    nodes, count = track.nodes, track.count
    x, y = nodes[skiff.node % count]
    best, closest = skiff.node, (x - px) ** 2 + (y - py) ** 2
    for absolute in range(skiff.node - TRACK_REACH, skiff.node + TRACK_REACH + 1):
        x, y = nodes[absolute % count]
        distance = (x - px) ** 2 + (y - py) ** 2
        if distance < closest:
            best, closest = absolute, distance
    skiff.node = best
    ahead = fraction(track, best, px, py)
    if ahead:
        skiff.progress = best * NODE_UNITS + ahead
    else:
        skiff.progress = (best - 1) * NODE_UNITS + fraction(track, best - 1, px, py)
