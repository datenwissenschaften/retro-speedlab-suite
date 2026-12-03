from functools import cache, lru_cache

import numpy as np
import pyxel
from numpy.typing import NDArray

from retrospeedlab.games.saltskid.codes import BRINE, DUNE, RAMP, ROCK
from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.geometry import Track, beside, track_of
from retrospeedlab.games.saltskid.palette import CREAM, DUSK, GOLD, NIGHT, OCHRE, SALT, SAND, SKY, TEAL, UMBER
from retrospeedlab.games.saltskid.terrain import field_of
from retrospeedlab.games.saltskid.themes import THEMES, Theme
from retrospeedlab.games.saltskid.trig import SINE, STEP_SHIFT, STEPS, UNIT
from retrospeedlab.games.saltskid.tuning import CELL

Pixels = NDArray[np.int64]
TILE = 64
SEEDS_PER_SIDE = 4
CRACK_WIDTH = 3
KERB_BAND = 3
STRIPE_NODES = 2
LINE_DEPTH = 6
CHECKER = 3
BORDER_PIXELS = 8
HEX = np.array(list("0123456789abcdef"))
QUARTER = STEPS // 4
CACHED_GROUNDS = 2


def noise(xs: Pixels, ys: Pixels) -> Pixels:
    return (xs * 73856093 ^ ys * 19349663) >> 3 & 0xFF


@cache
def crack_tile() -> NDArray[np.bool_]:
    spacing = TILE // SEEDS_PER_SIDE
    cells = np.arange(SEEDS_PER_SIDE)
    gx, gy = np.meshgrid(cells, cells)
    jitter = noise(gx, gy)
    seeds_x = (gx * spacing + jitter % spacing).ravel()
    seeds_y = (gy * spacing + (jitter >> 4) % spacing).ravel()
    ys, xs = np.mgrid[0:TILE, 0:TILE]
    dx = np.abs(xs[..., None] - seeds_x)
    dy = np.abs(ys[..., None] - seeds_y)
    dx, dy = np.minimum(dx, TILE - dx), np.minimum(dy, TILE - dy)
    distances = np.sort(np.sqrt(dx * dx + dy * dy), axis=2)
    return (distances[..., 1] - distances[..., 0]) < CRACK_WIDTH * 0.5


def node_arrays(track: Track) -> tuple[Pixels, Pixels, Pixels, Pixels]:
    nodes = np.asarray(track.nodes, dtype=np.int64)
    steps = (np.asarray(track.headings, dtype=np.int64) >> STEP_SHIFT) % STEPS
    sines = np.asarray(SINE, dtype=np.int64)
    return nodes[:, 0], nodes[:, 1], sines[steps], sines[(steps + QUARTER) % STEPS]


def nearest_pixels(course: Course, track: Track, xs: Pixels, ys: Pixels) -> tuple[Pixels, Pixels]:
    near = field_of(course).nearest[ys // CELL, xs // CELL].astype(np.int64)
    node_x, node_y, _, _ = node_arrays(track)
    best, closest = near, (xs - node_x[near]) ** 2 + (ys - node_y[near]) ** 2
    for step in (-1, 1):
        other = (near + step) % track.count
        distance = (xs - node_x[other]) ** 2 + (ys - node_y[other]) ** 2
        best = np.where(distance < closest, other, best)
        closest = np.minimum(distance, closest)
    return best, closest


def paint_sand(theme: Theme, xs: Pixels, ys: Pixels) -> Pixels:
    image = np.full(xs.shape, theme.sand, dtype=np.int64)
    wave = (ys + (np.sin(xs / 9.0) * 3).astype(np.int64) + xs // 23) % 9 == 0
    image[wave] = theme.ripple
    image[noise(xs, ys) % 41 == 0] = theme.speck
    return image


def paint_track(
    image: Pixels, course: Course, theme: Theme, best: Pixels, squared: Pixels, xs: Pixels, ys: Pixels
) -> None:
    road = squared <= course.half_width**2
    image[road] = theme.salt
    image[road & crack_tile()[ys % TILE, xs % TILE]] = theme.crack
    kerb = road & (squared > (course.half_width - KERB_BAND) ** 2)
    image[kerb] = np.where(best[kerb] // STRIPE_NODES % 2 == 0, theme.kerb, theme.salt)


def paint_bands(
    image: Pixels, course: Course, track: Track, theme: Theme, best: Pixels, xs: Pixels, ys: Pixels
) -> None:
    node_x, node_y, sines, cosines = node_arrays(track)
    side = ((ys - node_y[best]) * cosines[best] - (xs - node_x[best]) * sines[best]) // UNIT
    for band in course.bands:
        inside = (best >= band.start) & (best < band.end) & (side >= band.left) & (side <= band.right)
        if band.kind == BRINE:
            image[inside] = np.where(noise(xs[inside] // 2, ys[inside] // 3) % 7 == 0, SKY, TEAL)
        elif band.kind == DUNE:
            lit = (best[inside] - band.start) * 2 < band.end - band.start
            ripple = noise(xs[inside] // 4, ys[inside]) % 5 == 0
            image[inside] = np.where(lit, np.where(ripple, SAND, CREAM), np.where(ripple, OCHRE, UMBER))
        elif band.kind == RAMP:
            edge = best[inside] == band.end - 1
            image[inside] = np.where(edge, GOLD, np.where((xs[inside] + ys[inside]) // 2 % 3 == 0, OCHRE, UMBER))
        elif band.kind == ROCK:
            image[inside] = np.where(noise(xs[inside] // 3, ys[inside] // 3) % 3 == 0, theme.rock_light, theme.rock)


def paint_rocks(image: Pixels, course: Course, track: Track, theme: Theme, xs: Pixels, ys: Pixels) -> None:
    for rock in course.rocks:
        x, y = beside(track, rock.at, rock.side)
        dx, dy = xs - x, ys - y
        squared = dx * dx + dy * dy
        body = squared <= rock.radius**2
        image[body] = theme.rock
        image[body & (dx + dy < -rock.radius // 2)] = theme.rock_light
        image[body & (dx + dy > rock.radius // 2)] = theme.rock_dark
        image[body & (squared > (rock.radius - 1) ** 2)] = NIGHT


def paint_start(image: Pixels, course: Course, track: Track, xs: Pixels, ys: Pixels) -> None:
    node_x, node_y, sines, cosines = node_arrays(track)
    dx, dy = xs - node_x[0], ys - node_y[0]
    ahead = (dx * cosines[0] + dy * sines[0]) // UNIT
    side = (dy * cosines[0] - dx * sines[0]) // UNIT
    line = (ahead >= 0) & (ahead < LINE_DEPTH) & (np.abs(side) <= course.half_width)
    image[line] = np.where((ahead[line] // CHECKER + side[line] // CHECKER) % 2 == 0, NIGHT, SALT)


def paint_border(image: Pixels) -> None:
    height, width = image.shape
    ys, xs = np.mgrid[0:height, 0:width]
    edge = (xs < BORDER_PIXELS) | (ys < BORDER_PIXELS) | (xs >= width - BORDER_PIXELS) | (ys >= height - BORDER_PIXELS)
    image[edge] = np.where(noise(xs[edge], ys[edge]) % 4 == 0, DUSK, NIGHT)


def ground_pixels(course: Course) -> Pixels:
    track, theme = track_of(course), THEMES[course.theme]
    ys, xs = np.mgrid[0 : course.height, 0 : course.width].astype(np.int64)
    best, squared = nearest_pixels(course, track, xs, ys)
    image = paint_sand(theme, xs, ys)
    paint_track(image, course, theme, best, squared, xs, ys)
    paint_bands(image, course, track, theme, best, xs, ys)
    paint_start(image, course, track, xs, ys)
    paint_rocks(image, course, track, theme, xs, ys)
    paint_border(image)
    return image


@lru_cache(maxsize=CACHED_GROUNDS)
def ground_image(course: Course) -> pyxel.Image:
    pixels = ground_pixels(course)
    image = pyxel.Image(course.width, course.height)
    image.set(0, 0, ["".join(row) for row in HEX[pixels]])
    return image
