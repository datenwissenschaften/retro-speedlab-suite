import pyxel

from retrospeedlab.games.duskstep.palette import CREAM, INK, LEAF, ROOF, ROSE, SKY, STONE, SUN, TEAL, WOOD
from retrospeedlab.games.duskstep.sheet import FONT
from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.shared.lab import FLOOR_BOTTOM, FLOOR_Y, LabInk, draw_bricks, draw_pipe

LODGERS = 23
PER_FLOOR = 12
DOOR_PITCH, DOOR_WIDTH, DOOR_HEIGHT = 40, 24, 44
FIRST_DOOR = 82
GALLERY_Y = 100
FLOORS = (FLOOR_Y, GALLERY_Y)
STEP_RISE, STEP_RUN = 8, 7
STAIR_FOOT = 70
HALL_WIDTH = FIRST_DOOR + PER_FLOOR * DOOR_PITCH
FACES = (STONE, SUN, LEAF, ROSE, SKY, CREAM, TEAL)


def door_spot(number: int, scroll: int) -> tuple[int, int]:
    floor, slot = divmod(number - 1, PER_FLOOR)
    return FIRST_DOOR + slot * DOOR_PITCH - scroll, FLOORS[floor] - DOOR_HEIGHT


def lodger(x: int, y: int, number: int, clock: int) -> None:
    peek = min(8, clock // 2)
    face = FACES[number % len(FACES)]
    pyxel.circ(x + DOOR_WIDTH // 2, y + 20 - peek // 2, 7, face)
    for ear in (-5, 5):
        pyxel.tri(x + 12 + ear, y + 8, x + 12 + ear - 2, y + 15, x + 12 + ear + 2, y + 15, face)
    for eye in (-3, 3):
        pyxel.pset(x + 12 + eye, y + 19 - peek // 2, INK)
    pyxel.line(x + 10, y + 23 - peek // 2, x + 14, y + 23 - peek // 2, INK)


def door(number: int, scroll: int, opened: int, clock: int) -> None:
    x, y = door_spot(number, scroll)
    if not -DOOR_PITCH < x < pyxel.width:
        return
    pyxel.rect(x - 3, y - 3, DOOR_WIDTH + 6, DOOR_HEIGHT + 3, INK)
    if opened >= 0:
        pyxel.rect(x, y, DOOR_WIDTH, DOOR_HEIGHT, SUN)
        lodger(x, y + 6, number, opened)
        pyxel.rect(x, y, 5, DOOR_HEIGHT, WOOD)
    else:
        pyxel.rect(x, y, DOOR_WIDTH, DOOR_HEIGHT, WOOD)
        pyxel.line(x + DOOR_WIDTH // 2, y + 2, x + DOOR_WIDTH // 2, y + DOOR_HEIGHT - 2, INK)
        pyxel.circ(x + DOOR_WIDTH - 5, y + DOOR_HEIGHT // 2, 1, SUN)
        pyxel.rect(x + 2, y + DOOR_HEIGHT - 1, DOOR_WIDTH - 4, 1, SUN if (number + clock // 40) % 4 else WOOD)
    label = f"{number:02d}"
    pyxel.rect(x + (DOOR_WIDTH - 15) // 2, y - 12, 15, 9, ROOF)
    write(FONT, x + (DOOR_WIDTH - text_width(label, 1)) // 2, y - 10, label, SUN, 1)


def gallery(scroll: int, ink: LabInk) -> None:
    left = STAIR_FOOT - scroll
    pyxel.rect(left, GALLERY_Y, HALL_WIDTH, 6, ink.wood)
    pyxel.line(left, GALLERY_Y, left + HALL_WIDTH, GALLERY_Y, ink.shine)
    draw_pipe(ink, left, GALLERY_Y - 22, HALL_WIDTH, 3)
    for post in range(left, left + HALL_WIDTH, 12):
        pyxel.line(post, GALLERY_Y - 20, post, GALLERY_Y, ink.brass)


def stairs(scroll: int, ink: LabInk) -> None:
    for step in range((FLOOR_Y - GALLERY_Y) // STEP_RISE):
        x, y = STAIR_FOOT - scroll - (step + 1) * STEP_RUN, FLOOR_Y - (step + 1) * STEP_RISE
        pyxel.rect(x, y, STAIR_FOOT - scroll - x + 6, STEP_RISE, ink.wood)
        pyxel.line(x, y, STAIR_FOOT - scroll + 5, y, ink.shine)
    for lift in (0, 1):
        pyxel.line(STAIR_FOOT - scroll + 4, FLOOR_Y - 22 + lift, 2 - scroll, GALLERY_Y - 22 + lift, ink.brass)
    for step in range(0, (FLOOR_Y - GALLERY_Y) // STEP_RISE, 2):
        x, y = STAIR_FOOT - scroll - step * STEP_RUN, FLOOR_Y - step * STEP_RISE
        pyxel.line(x, y - 1, x, y - 20, ink.brass)


def draw_hall(scroll: int, opened: tuple[int, ...], ink: LabInk, clock: int) -> None:
    pyxel.cls(ink.dark)
    draw_bricks(ink, 0, 0, pyxel.width, FLOOR_Y)
    for number in range(1, LODGERS + 1):
        door(number, scroll, opened[number - 1], clock)
    gallery(scroll, ink)
    stairs(scroll, ink)
    pyxel.rect(0, FLOOR_Y, pyxel.width, FLOOR_BOTTOM - FLOOR_Y, ink.wood)
    pyxel.line(0, FLOOR_Y, pyxel.width, FLOOR_Y, ink.shine)
    pyxel.rect(0, FLOOR_BOTTOM, pyxel.width, pyxel.height - FLOOR_BOTTOM, ink.dark)
    for lamp in range(FIRST_DOOR - 8 - scroll, pyxel.width, DOOR_PITCH * 2):
        pyxel.circ(lamp, GALLERY_Y + 22, 3, ink.steam)


SHUT = (-1,) * LODGERS
