import pyxel

from retrospeedlab.games.goose_joust.cast import SMALL, WIDE, blit
from retrospeedlab.games.goose_joust.palette import BARK, BEAK, GOLD, INK, MIST, NIGHT, SKY, STONE, WATER, WHITE, WOOD
from retrospeedlab.games.goose_joust.sheet import FONT
from retrospeedlab.games.shared.lab import FLOOR_Y, LabInk, draw_bricks, draw_lab_room

ROOM = 19
LAB_INK = LabInk(FONT, INK, BARK, INK, GOLD, BEAK, WHITE, MIST, NIGHT, GOLD, WOOD)
BROOD = 3
HONK_AT, HONK_FRAMES = 96, 30
CLOSE_LINE, WONK_SINK = 140, 10
BUBBLE_TRIP = 30
NOTE_GAP = 15


def bob(clock: int, phase: int) -> int:
    return round(pyxel.sin(clock * 6 + phase * 80) * 1.5)


def bath_water(left: int, top: int, width: int, clock: int) -> None:
    pyxel.elli(left, top - 6, width, 14, STONE)
    pyxel.elli(left + 3, top - 4, width - 6, 10, WATER)
    for ripple in range(3):
        x = left + 10 + (clock // 2 + ripple * 23) % max(1, width - 24)
        pyxel.line(x, top + 1, x + 6, top + 1, SKY)


def bath_front(left: int, top: int, width: int, height: int) -> None:
    pyxel.rect(left + 4, top + 2, width - 8, height, MIST)
    pyxel.elli(left, top + height - 6, width, 12, MIST)
    pyxel.line(left + 4, top + 2, left + width - 5, top + 2, WHITE)
    pyxel.line(left + 8, top + height + 4, left + width - 9, top + height + 4, STONE)
    for x in (left + 6, left + width - 8):
        pyxel.rect(x, top + 6, 2, height - 6, STONE)
    for rivet in range(left + 14, left + width - 10, 12):
        pyxel.pset(rivet, top + 6, STONE)


def brood(left: int, gap: int, line: int, sink: int, scale: int, clock: int) -> None:
    for index in range(BROOD):
        low = sink if index == BROOD - 1 else 0
        blit("Gosling", left + index * gap, line + low + bob(clock, index), False, scale)


def notes_burst(x: int, y: int, since: int) -> None:
    for note in range(3):
        rise = since - note * NOTE_GAP
        if 0 <= rise < 50:
            blit("Note", x + note * 8, y - rise, note == 1, SMALL)


def room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    left, top, width = 28, 150, 124
    bath_water(left, top, width, clock)
    honking = HONK_AT <= clock < HONK_AT + HONK_FRAMES and clock // 6 % 2
    blit("Mabel honk" if honking else "Mabel", 62, top + 8 + bob(clock, 4), False, WIDE)
    brood(96, 18, top + 6, 3, WIDE, clock)
    bath_front(left, top, width, 22)
    if clock >= HONK_AT:
        notes_burst(74, top - 30, clock - HONK_AT)
    if clock % 50 < 8:
        for drop in range(3):
            pyxel.pset(130 + drop * 4, top - 6 - clock % 50 + drop, WHITE)


def row(clock: int) -> None:
    draw_bricks(LAB_INK, 0, 0, pyxel.width, FLOOR_Y)
    bath_water(8, CLOSE_LINE, 240, clock)
    brood(64, 64, CLOSE_LINE + 2, WONK_SINK + bob(clock, 7), 4, clock)
    bath_front(8, CLOSE_LINE, 240, 44)
    wonk = 64 + 2 * 64
    for bubble in range(3):
        rise = (clock + bubble * BUBBLE_TRIP // 3) % BUBBLE_TRIP
        pyxel.circb(wonk + 14 + bubble * 3, CLOSE_LINE - 2 - rise, 1 + bubble % 2, WHITE)
