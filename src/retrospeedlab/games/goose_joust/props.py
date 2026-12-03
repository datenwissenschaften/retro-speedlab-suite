import pyxel

from retrospeedlab.games.goose_joust.body import Ledge
from retrospeedlab.games.goose_joust.draw import faded, solid
from retrospeedlab.games.goose_joust.palette import BARK, GOLD, INK, LEAF, MIST, MOSS, ROSE, SKY, STONE, WHITE, WOOD
from retrospeedlab.games.goose_joust.trig import swing
from retrospeedlab.games.goose_joust.tuning import ARENA_HEIGHT, ARENA_WIDTH

WAVE_PERIOD = 90
POST_EVERY = 28


def spans(ledge: Ledge) -> list[tuple[int, int]]:
    right = ledge.left + ledge.width
    if right <= ARENA_WIDTH:
        return [(ledge.left, ledge.width)]
    return [(ledge.left, ARENA_WIDTH - ledge.left), (0, right - ARENA_WIDTH)]


def plank(ledge: Ledge, depth: int) -> None:
    for left, width in spans(ledge):
        for x in range(left + 4, left + width - 2, POST_EVERY):
            pyxel.rect(x, ledge.top + 4, 3, depth, BARK)
        pyxel.rect(left, ledge.top, width, 4, WOOD)
        pyxel.line(left, ledge.top, left + width - 1, ledge.top, GOLD)
        pyxel.line(left, ledge.top + 4, left + width - 1, ledge.top + 4, BARK)
        for x in range(left + 7, left + width - 1, 8):
            pyxel.pset(x, ledge.top + 2, BARK)


def hung(ledge: Ledge) -> None:
    for left, width in spans(ledge):
        for x in (left + 3, left + width - 4):
            pyxel.line(x, 0, x, ledge.top, BARK)
            pyxel.pset(x, ledge.top - 2, GOLD)
    plank(ledge, 0)


def bank(ledge: Ledge) -> None:
    for left, width in spans(ledge):
        pyxel.rect(left, ledge.top, width, ARENA_HEIGHT - ledge.top, BARK)
        pyxel.rect(left, ledge.top, width, 3, LEAF)
        pyxel.line(left, ledge.top + 3, left + width - 1, ledge.top + 3, MOSS)
        for x in range(left + 3, left + width - 2, 7):
            pyxel.pset(x, ledge.top + 6 + x % 3, WOOD)


def beam(ledge: Ledge) -> None:
    for left, width in spans(ledge):
        pyxel.rect(left, ledge.top, width, 7, BARK)
        pyxel.rect(left, ledge.top, width, 2, WOOD)
        for x in range(left + 5, left + width - 2, 12):
            pyxel.pset(x, ledge.top + 4, STONE)


def hay(ledge: Ledge) -> None:
    for left, width in spans(ledge):
        pyxel.rect(left, ledge.top, width, 12, GOLD)
        pyxel.rect(left, ledge.top + 9, width, 3, WOOD)
        for x in range(left + 3, left + width - 1, 5):
            pyxel.line(x, ledge.top + 1, x - 1, ledge.top + 8, WOOD)
        pyxel.line(left, ledge.top, left + width - 1, ledge.top, WHITE)


def stone(ledge: Ledge, crenel: bool) -> None:
    for left, width in spans(ledge):
        pyxel.rect(left, ledge.top, width, 10, STONE)
        pyxel.line(left, ledge.top, left + width - 1, ledge.top, MIST)
        for x in range(left, left + width, 8):
            pyxel.line(x, ledge.top + 1, x, ledge.top + 9, INK)
        pyxel.line(left, ledge.top + 5, left + width - 1, ledge.top + 5, INK)
        if crenel:
            for x in range(left + 2, left + width - 4, 10):
                pyxel.rect(x, ledge.top + 10, 5, 4, STONE)


def roof(ledge: Ledge) -> None:
    for left, width in spans(ledge):
        pyxel.rect(left, ledge.top, width, 3, STONE)
        pyxel.line(left, ledge.top, left + width - 1, ledge.top, MIST)


def water(line: int, time: int, deep: int, crest: int) -> None:
    pyxel.rect(0, line, ARENA_WIDTH, ARENA_HEIGHT - line, deep)
    for x in range(0, ARENA_WIDTH, 2):
        lift = swing(x * 4 + time * 2, WAVE_PERIOD * 4, 2)
        pyxel.pset(x, line + lift, crest)
        pyxel.pset(x + 1, line + lift, crest)
    faded(0.35)
    for row in range(line + 5, ARENA_HEIGHT, 4):
        shift = (time // 3 + row * 7) % 32
        for x in range(-32 + shift, ARENA_WIDTH, 32):
            pyxel.line(x, row, x + 9, row, SKY)
    solid()


def reeds(x: int, base: int, height: int, frame: int) -> None:
    for index in range(4):
        lean = swing(frame * 2 + index * 40, 256, 2)
        top = base - height + index * 3 % 7
        pyxel.line(x + index * 3, base, x + index * 3 + lean, top, MOSS if index % 2 else LEAF)
        if index % 2 == 0:
            pyxel.rect(x + index * 3 + lean - 1, top, 2, 4, BARK)


def flower(x: int, y: int) -> None:
    pyxel.pset(x, y, ROSE)
    pyxel.pset(x + 1, y, WHITE)
    pyxel.pset(x, y + 1, ROSE)


def cloud(x: int, y: int, size: int, color: int) -> None:
    for left in (x, x + ARENA_WIDTH + size * 3, x - ARENA_WIDTH - size * 3):
        pyxel.circ(left, y, size, color)
        pyxel.circ(left + size, y - size // 2, size, color)
        pyxel.circ(left + size * 2, y, size - 1, color)
        pyxel.rect(left, y, size * 2, size, color)


def drift(origin: int, frame: int, slowness: int, size: int) -> int:
    span = ARENA_WIDTH + size * 4
    return (origin + frame // slowness) % span - size * 2
