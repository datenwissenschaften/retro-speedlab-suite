import pyxel

from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import DOOR_WIDTH, DOOR_X, DOOR_Y, FLOOR_Y, draw_bricks, draw_lab_room
from retrospeedlab.games.windrung.cast import CLOSE, HERO, LAB_INK, PROP, WALK, act, balloon, blit, person
from retrospeedlab.games.windrung.palette import GOLD, INK, NIGHT, PALE, PEACH, SKY, SLATE

ROOM = 23
BALLOON_X = 104
BURNS = ((70, 100), (118, 150))
DOOR_SHUT = 30
STREET_Y = 176
LAB_WALL = 196

ROOM_MOVES = (
    person(WALK, (DOOR_X + DOOR_WIDTH // 2, FLOOR_Y), (150, FLOOR_Y), (0, 54)),
    person(("Brisa",), (150, FLOOR_Y), (150, FLOOR_Y), (54, 80)),
    person(("Brisa wave",), (150, FLOOR_Y), (150, FLOOR_Y), (80, 118)),
    person(("Brisa",), (150, FLOOR_Y), (150, FLOOR_Y), (118, 170)),
)
NINA_WALK = Move(("Nina",), 6, (-10, STREET_Y), (100, STREET_Y), 0, 60, 0, True, HERO)
NINA_MOVES = (
    NINA_WALK,
    Move(("Nina",), 6, (100, STREET_Y), (100, STREET_Y), 60, 120, 0, True, HERO),
    Move(("Nina bow",), 6, (100, STREET_Y), (100, STREET_Y), 120, 156, 0, True, HERO),
    Move(("Nina",), 6, (100, STREET_Y), (100, STREET_Y), 156, 180, 0, True, HERO),
)
CARRIED = Move(("Letter",), 6, (110, STREET_Y - 14), (110, STREET_Y - 14), 0, 60, 0, False, HERO)
HELD_UP = Move(("Letter",), 6, (110, STREET_Y - 14), (114, STREET_Y - 40), 60, 76, 0, False, HERO)
THROWN = Move(("Letter",), 6, (114, STREET_Y - 40), (166, STREET_Y - 16), 92, 112, 24, False, HERO)
BRISA_MOVES = (
    person(("Brisa",), (176, STREET_Y), (176, STREET_Y), (0, 92)),
    person(("Brisa wave",), (176, STREET_Y), (176, STREET_Y), (92, 180)),
)


def burning(clock: int) -> bool:
    return any(start <= clock < end for start, end in BURNS)


def room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    if clock < DOOR_SHUT:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    for row, count in enumerate((4, 3, 2)):
        for spot in range(count):
            blit("Letter", 36 + row * 5 + spot * 9, FLOOR_Y - row * 6, False, PROP)
    lift = 3 if burning(clock) else 0
    balloon(BALLOON_X, FLOOR_Y - lift, CLOSE, clock, burning(clock))
    for move in ROOM_MOVES:
        act(move, clock)


def handover(clock: int) -> None:
    pyxel.cls(SKY)
    pyxel.rect(0, 60, pyxel.width, STREET_Y - 60, PALE)
    pyxel.rect(0, 110, pyxel.width, STREET_Y - 110, PEACH)
    pyxel.circ(60, 104, 16, GOLD)
    for x in range(0, LAB_WALL, 40):
        height = 30 + x * 7 % 36
        pyxel.rect(x, STREET_Y - height, 34, height, SLATE)
        pyxel.tri(x - 2, STREET_Y - height, x + 36, STREET_Y - height, x + 17, STREET_Y - height - 12, SLATE)
    draw_bricks(LAB_INK, LAB_WALL, 30, pyxel.width, STREET_Y)
    pyxel.rect(LAB_WALL + 15, 105, 36, STREET_Y - 105, GOLD)
    pyxel.rect(LAB_WALL + 18, 108, 30, STREET_Y - 108, INK)
    pyxel.rect(0, STREET_Y, pyxel.width, 200 - STREET_Y, SLATE)
    for x in range(0, pyxel.width, 16):
        pyxel.line(x, STREET_Y + 2, x + 8, STREET_Y + 2, NIGHT)
    for move in (*NINA_MOVES, *BRISA_MOVES):
        act(move, clock)
    for move in (CARRIED, HELD_UP, THROWN):
        act(move, clock)
    if 76 <= clock < 92:
        blit("Letter", 114, STREET_Y - 40, False, HERO)
    if clock >= 112:
        blit("Letter", 166, STREET_Y - 16, False, HERO)
