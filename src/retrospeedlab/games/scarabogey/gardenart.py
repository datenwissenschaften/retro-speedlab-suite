from collections.abc import Callable

import pyxel

from retrospeedlab.games.scarabogey.palette import (
    BARK,
    CREAM,
    GOLD,
    GRASS,
    INK,
    LEAF,
    LIME,
    MOSS,
    NIGHT,
    RED,
    SAND,
    SKY,
    SOIL,
    STONE,
    TEAL,
)
from retrospeedlab.games.scarabogey.palette import WATER as WATER_COLOR
from retrospeedlab.games.scarabogey.tuning import TILE

Ornament = Callable[[pyxel.Image, int, int, int], None]
LANDMARK_TILES = 3


def daisies(image: pyxel.Image, x: int, y: int, seed: int) -> None:
    for petal in range(2):
        px, py = x + 2 + (seed >> petal) % 9, y + 2 + (seed >> (petal + 2)) % 9
        image.pset(px - 1, py, CREAM)
        image.pset(px + 1, py, CREAM)
        image.pset(px, py - 1, CREAM)
        image.pset(px, py + 1, CREAM)
        image.pset(px, py, GOLD)


def roses(image: pyxel.Image, x: int, y: int, seed: int) -> None:
    image.circ(x + 8, y + 9, 5, LEAF)
    for bud in range(3):
        image.pset(x + 5 + (seed >> bud) % 7, y + 6 + (seed >> (bud + 3)) % 6, RED)


def lilies(image: pyxel.Image, x: int, y: int, seed: int) -> None:
    image.elli(x + 1, y + 3, 14, 10, WATER_COLOR)
    image.circ(x + 5 + seed % 5, y + 8, 3, LEAF)
    image.pset(x + 5 + seed % 5, y + 6, WATER_COLOR)
    image.pset(x + 11, y + 6, SKY)


def herbs(image: pyxel.Image, x: int, y: int, seed: int) -> None:
    image.rect(x + 5, y + 9, 7, 5, BARK)
    image.line(x + 5, y + 9, x + 11, y + 9, SAND)
    for sprig in range(3):
        image.line(x + 6 + sprig * 2, y + 8, x + 5 + sprig * 3, y + 3 + (seed >> sprig) % 3, LIME)


def stepping_stones(image: pyxel.Image, x: int, y: int, seed: int) -> None:
    image.elli(x + 2 + seed % 4, y + 4, 9, 6, STONE)
    image.line(x + 3 + seed % 4, y + 4, x + 8 + seed % 4, y + 4, CREAM)


def crystals(image: pyxel.Image, x: int, y: int, seed: int) -> None:
    image.tri(x + 4, y + 14, x + 9, y + 14, x + 6, y + 2 + seed % 5, TEAL)
    image.tri(x + 8, y + 14, x + 13, y + 14, x + 11, y + 6 + seed % 4, SKY)
    image.line(x + 6, y + 13, x + 6, y + 5 + seed % 5, CREAM)


def scraps(image: pyxel.Image, x: int, y: int, seed: int) -> None:
    image.line(x + 3, y + 10, x + 7, y + 8 + seed % 3, SAND)
    image.line(x + 7, y + 8 + seed % 3, x + 10, y + 11, SAND)
    image.pset(x + 12, y + 4 + seed % 4, RED)
    image.rect(x + 3, y + 3, 3, 2, GOLD)


ORNAMENTS: tuple[Ornament, ...] = (daisies, roses, lilies, herbs, stepping_stones, crystals, scraps)


def gnome(image: pyxel.Image, x: int, y: int) -> None:
    image.elli(x - 10, y + 14, 20, 6, MOSS)
    image.rect(x - 6, y - 2, 13, 16, TEAL)
    image.circ(x, y - 6, 5, SAND)
    image.tri(x - 6, y - 8, x + 6, y - 8, x, y - 22, RED)
    image.tri(x - 4, y - 4, x + 4, y - 4, x, y + 6, CREAM)
    image.pset(x - 2, y - 7, INK)
    image.pset(x + 2, y - 7, INK)


def rose_arch(image: pyxel.Image, x: int, y: int) -> None:
    image.circb(x, y, 18, BARK)
    image.circb(x, y, 17, BARK)
    image.line(x - 18, y, x - 18, y + 18, BARK)
    image.line(x + 18, y, x + 18, y + 18, BARK)
    for bloom in range(9):
        bx, by = ((-16, 0), (-14, -9), (-8, -15), (0, -17), (8, -15), (14, -9), (16, 0), (-18, 10), (18, 10))[bloom]
        image.circ(x + bx, y + by, 2, LEAF)
        image.pset(x + bx, y + by, RED)


def frog(image: pyxel.Image, x: int, y: int) -> None:
    image.elli(x - 20, y - 4, 40, 22, WATER_COLOR)
    image.circ(x, y + 6, 11, LEAF)
    image.elli(x - 8, y - 6, 16, 12, GRASS)
    image.circ(x - 5, y - 7, 3, LIME)
    image.circ(x + 5, y - 7, 3, LIME)
    image.pset(x - 5, y - 7, INK)
    image.pset(x + 5, y - 7, INK)
    image.line(x - 3, y - 1, x + 3, y - 1, MOSS)


def sundial(image: pyxel.Image, x: int, y: int) -> None:
    image.rect(x - 5, y, 11, 16, STONE)
    image.elli(x - 14, y - 6, 29, 10, CREAM)
    image.tri(x, y - 2, x + 9, y - 2, x, y - 12, SOIL)
    for hour in range(-12, 13, 6):
        image.pset(x + hour, y - 1, INK)


def lantern(image: pyxel.Image, x: int, y: int) -> None:
    image.rect(x - 3, y + 2, 7, 14, STONE)
    image.rect(x - 10, y + 15, 21, 4, STONE)
    image.rect(x - 7, y - 8, 15, 10, STONE)
    image.rect(x - 4, y - 6, 9, 6, GOLD)
    image.tri(x - 12, y - 8, x + 12, y - 8, x, y - 18, STONE)
    image.line(x - 12, y - 8, x + 12, y - 8, CREAM)


def geode(image: pyxel.Image, x: int, y: int) -> None:
    image.circ(x, y, 16, STONE)
    image.circ(x, y, 12, NIGHT)
    for spike in range(8):
        sx = x - 10 + spike * 3
        image.tri(sx - 2, y + 10, sx + 2, y + 10, sx, y - 6 + spike * 5 % 9, TEAL if spike % 2 else SKY)


def compost_bin(image: pyxel.Image, x: int, y: int) -> None:
    image.rect(x - 16, y - 8, 33, 24, BARK)
    for plank in range(-12, 17, 7):
        image.line(x + plank, y - 8, x + plank, y + 15, SOIL)
    image.elli(x - 14, y - 14, 29, 10, SOIL)
    image.line(x - 8, y - 12, x - 2, y - 15, SAND)
    image.line(x - 2, y - 15, x + 4, y - 11, SAND)
    image.pset(x + 8, y - 12, RED)
    image.pset(x + 10, y - 11, GOLD)


LANDMARKS = (gnome, rose_arch, frog, sundial, lantern, geode, compost_bin)


def ornament(image: pyxel.Image, theme: int, column: int, row: int, seed: int) -> None:
    ORNAMENTS[theme % len(ORNAMENTS)](image, column * TILE, row * TILE, seed)


def landmark(image: pyxel.Image, theme: int, column: int, row: int) -> None:
    middle = LANDMARK_TILES * TILE // 2
    LANDMARKS[theme % len(LANDMARKS)](image, column * TILE + middle, row * TILE + middle)
