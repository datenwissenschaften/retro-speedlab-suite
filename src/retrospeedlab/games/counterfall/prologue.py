import pyxel

from retrospeedlab.games.counterfall.cast import (
    FLOUR,
    HERO,
    LAB_INK,
    PROP,
    RUN_CYCLE,
    act,
    blit,
    broom,
    capped,
    dust,
    lying,
    notes,
    walk,
)
from retrospeedlab.games.counterfall.corridor import FLOOR, KIT_TALL, iron, kit_flipping, strips
from retrospeedlab.games.counterfall.mill import (
    CROWN_FALLEN,
    CROWN_HOME,
    DAWN,
    DAY,
    DUSK,
    GROUND_Y,
    WHEEL_X,
    WHEEL_Y,
    far_mill,
    gears,
    maw,
    mill_front,
    mill_room,
    sparks,
    valley,
    wheel_yard,
)
from retrospeedlab.games.counterfall.palette import BONE, CYAN, FOG, GOLD, GREEN, INK, NIGHT, RED, RUST, TEAL
from retrospeedlab.games.counterfall.sheet import FONT
from retrospeedlab.games.counterfall.themes import THEMES
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Move, Shot
from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.shared.lab import (
    FLOOR_Y,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WINDOW_X,
    WINDOW_Y,
    draw_gear,
    draw_lab_room,
)

ROOM = 6
PANE_GROUND = WINDOW_Y + WINDOW_HEIGHT - 8
SWEEP_X, SWEEP_REACH, GLANCE = 132, 26, (96, 140)
ROPE_TURN = 9
TURNERS = (80, 176)
HAND_Y = GROUND_Y - 13
TRIP, STANDS, SHUTS = 78, 150, (104, 126)
HOB_DOOR, HANDED, INSIDE = 214, (58, 78), 110
GEAR_NAMES = (("PINION", 122, 62, 112), ("SPUR", 160, 125, 144), ("CROWN", 198, 124, 172))
POINT_EVERY = 28
CHIME_EVERY = 24
POKE, SLUMP = 70, 96
CHOMP_EVERY, REVEAL = 18, 48
GEAR_BITTEN = (92, 116)
STANDS_UP, BUBBLE, FLIP_CUT = 50, 40, 92
RUN_FLIPS = (26, 70)


def rope(left: int, right: int, hands: int, depth: int, color: int) -> None:
    last = (left, hands)
    for step in range(1, 9):
        x = left + (right - left) * step // 8
        point = (x, hands + depth * 4 * step * (8 - step) // 64)
        pyxel.line(*last, *point, color)
        last = point


def skipping(clock: int) -> None:
    pyxel.clip(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT)
    pyxel.rect(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT, CYAN)
    pyxel.circ(WINDOW_X + 42, WINDOW_Y + 10, 5, GOLD)
    pyxel.elli(WINDOW_X - 10, PANE_GROUND - 6, 50, 20, TEAL)
    pyxel.rect(WINDOW_X, PANE_GROUND, WINDOW_WIDTH, 8, GREEN)
    swing = pyxel.cos(clock * ROPE_TURN)
    for x in (WINDOW_X + 8, WINDOW_X + WINDOW_WIDTH - 8):
        blit("Kid", x, PANE_GROUND + 2, x > WINDOW_X + 20, PROP)
    hop = max(0, round(swing * 6))
    blit("Kid hop" if hop > 2 else "Kid", WINDOW_X + 26, PANE_GROUND + 2 - hop, False, PROP)
    rope(WINDOW_X + 11, WINDOW_X + WINDOW_WIDTH - 11, PANE_GROUND - 6, round(8 + swing * 9), BONE)
    pyxel.clip()
    pyxel.rect(WINDOW_X, WINDOW_Y + WINDOW_HEIGHT // 2 - 1, WINDOW_WIDTH, 3, LAB_INK.wood)


def sweeping(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    skipping(clock)
    for index, x in enumerate((206, 226, 216)):
        blit("Sack", x, FLOOR_Y - (22 if index == 2 else 0), False, HERO if index < 2 else PROP)
    glancing = GLANCE[0] <= clock < GLANCE[1]
    x = SWEEP_X + (0 if glancing else round(pyxel.sin(clock * 3) * SWEEP_REACH))
    left = glancing or pyxel.cos(clock * 3) < 0
    side = -1 if left else 1
    broom(x + side * 6, FLOOR_Y, side * 10)
    blit("Kit stand" if glancing else RUN_CYCLE[clock // 6 % len(RUN_CYCLE)], x, FLOOR_Y, left, HERO)
    if not glancing:
        dust(x + side * 16, FLOOR_Y, clock % 24, FLOUR)


def tripping(clock: int) -> None:
    valley(DAY, clock)
    for x, y, shut in ((24, 120, SHUTS[0]), (222, 116, SHUTS[1])):
        far_mill(x, y, clock >= shut)
        dust(x + 9, y + 14, clock - shut, (BONE, FOG))
    for x in TURNERS:
        blit("Kid", x, GROUND_Y, x > pyxel.width // 2, HERO)
    depth = 13 if clock >= TRIP else round(-14 + pyxel.cos(clock * ROPE_TURN) * 27)
    rope(TURNERS[0] + 8, TURNERS[1] - 8, HAND_Y, depth, BONE)
    if clock < TRIP:
        x = min(128, -10 + clock * 2)
        hop = 3 if TRIP - 10 <= clock < TRIP - 2 else 0
        blit(RUN_CYCLE[clock // 5 % 4] if x < 128 else "Kit stand", x, GROUND_Y - hop, False, HERO)
        return
    if clock >= STANDS:
        blit("Kit stand", 134, GROUND_Y, clock // 20 % 2 == 0, HERO)
        return
    lying("Kit fall", 136, GROUND_Y, HERO)
    dust(136, GROUND_Y, clock - TRIP, (BONE, FOG))
    for star in range(3):
        turn = clock * 8 + star * 120
        pyxel.rect(132 + pyxel.cos(turn) * 10, GROUND_Y - 22 + pyxel.sin(turn) * 3, 2, 2, GOLD)


DOORWAY = walk(RUN_CYCLE, (-12, GROUND_Y), (150, GROUND_Y), (0, 46))
GOING_IN = walk(RUN_CYCLE, (150, GROUND_Y), (199, GROUND_Y), (88, INSIDE))
BROOM_PASSES = Move(("Kit stand",), 4, (192, GROUND_Y), (158, GROUND_Y), HANDED[0], HANDED[1], 12, False, PROP)


def doorstep(clock: int) -> None:
    valley(DUSK, clock)
    mill_front(True, clock)
    blit("Hob glad" if clock >= HANDED[1] else "Hob", HOB_DOOR, GROUND_Y, True, HERO)
    capped("Hob", HOB_DOOR, GROUND_Y, HERO)
    if clock < HANDED[0]:
        pyxel.rect(HOB_DOOR - 20, GROUND_Y - 14, 8, 3, BONE)
        broom(192, GROUND_Y + 2, -4)
    elif clock < HANDED[1]:
        x, y = BROOM_PASSES.place(clock)
        broom(x, y + 2, -4)
    if clock >= GOING_IN.begin:
        pyxel.dither(max(0.0, 1 - (clock - GOING_IN.begin) / 24))
        act(GOING_IN, clock)
        pyxel.dither(1.0)
        return
    if DOORWAY.shown(clock):
        act(DOORWAY, clock)
    else:
        blit("Kit stand", 150, GROUND_Y, False, HERO)
    if clock >= HANDED[1]:
        broom(158, GROUND_Y + 2, 4)


def lessons(clock: int) -> None:
    mill_room(DUSK)
    gears(clock * 2, CROWN_HOME)
    name, x, y, rim = GEAR_NAMES[min(len(GEAR_NAMES) - 1, clock // POINT_EVERY)]
    width = text_width(name, 1) + 6
    pyxel.rect(x - width // 2, y, width, 11, BONE)
    pyxel.rectb(x - width // 2, y, width, 11, RUST)
    write(FONT, x - width // 2 + 3, y + 2, name, NIGHT, 1)
    blit("Hob", 80, GROUND_Y, False, HERO)
    capped("Hob", 80, GROUND_Y, HERO)
    tip = (rim, y + (16 if y < 100 else -16))
    pyxel.line(90, GROUND_Y - 16, *tip, BONE)
    pyxel.circ(*tip, 2, BONE)
    blit("Kit stand", 42, GROUND_Y + clock // 14 % 2, False, HERO)
    broom(50, GROUND_Y + 2, 4)


def welcomed(clock: int) -> None:
    if clock < INSIDE:
        doorstep(clock)
    else:
        lessons(clock - INSIDE)


def chimes(clock: int) -> None:
    wheel_yard(DUSK, clock * 2, 3, True, clock)
    for chime in range(5):
        since = (clock - chime * CHIME_EVERY) % (CHIME_EVERY * 5)
        notes(WHEEL_X - 30 + chime * 16, WHEEL_Y - 40, since, CHIME_EVERY * 5)
    blit("Kit stand", 206, GROUND_Y, clock // 30 % 2 == 0, HERO)
    blit("Hob glad", 232, GROUND_Y, True, HERO)
    capped("Hob", 232, GROUND_Y, HERO)


def notice() -> None:
    pyxel.rect(84, 42, 60, 32, BONE)
    pyxel.rectb(84, 42, 60, 32, RUST)
    pyxel.circ(114, 43, 2, RED)
    write(FONT, 93, 47, "HARVEST", RUST, 1)
    write(FONT, 87, 56, "BREAD DAY", RUST, 1)
    blit("Loaf", 114, 72, False, PROP)


def stopped(clock: int) -> None:
    mill_room(DAWN)
    gears(0, (CROWN_FALLEN[0], CROWN_FALLEN[1] + round(pyxel.sin(clock * 6))))
    notice()
    for index, x in enumerate((150, 176)):
        blit("Sack empty" if index or clock >= POKE else "Sack", x, GROUND_Y, False, HERO)
    dust(150, GROUND_Y - 4, clock - POKE, FLOUR)
    hob = "Hob sad" if clock >= SLUMP else "Hob"
    sink = int(clock >= SLUMP)
    blit(hob, 116, GROUND_Y + sink, False, HERO)
    capped("Hob", 116, GROUND_Y + sink, HERO)
    if POKE - 12 <= clock < POKE + 6:
        pyxel.rect(126, GROUND_Y - 14, 10, 3, BONE)
    blit("Kit stand", 76, GROUND_Y, False, HERO)
    for mote in range(6):
        pyxel.pset(60 + mote * 31, 40 + (clock + mote * 37) % 120, FOG)


def gnawing(clock: int) -> None:
    pyxel.cls(INK)
    bite = clock % CHOMP_EVERY
    if clock >= REVEAL and bite < 3:
        pyxel.camera(bite % 2 * 4 - 2, 1)
    pyxel.dither(0.4)
    for x, y, radius in ((40, 60, 20), (220, 50, 14), (230, 150, 24)):
        pyxel.circb(x, y, radius, NIGHT)
        pyxel.circb(x, y, radius - 4, NIGHT)
    pyxel.dither(1.0)
    if clock < REVEAL:
        if clock % 30 > 3:
            for eye in (-1, 1):
                pyxel.circ(150 + eye * 6, 96, 2, RED)
        return
    pyxel.dither(min(1.0, (clock - REVEAL) / 30))
    pyxel.circ(150, 110, 70, NIGHT)
    draw_gear(*GEAR_BITTEN, 30, clock // CHOMP_EVERY * 9, LAB_INK)
    maw(150, 112, 2, 0 if bite < 6 else 6, RED)
    pyxel.dither(1.0)
    sparks(GEAR_BITTEN[0] + 30, GEAR_BITTEN[1] - 4, bite)


PROMISE_MOVES = (
    Move(("Kit stand",), 4, (100, GROUND_Y), (100, GROUND_Y), 0, 30, 0, False, HERO),
    Move(("Kit promise",), 4, (100, GROUND_Y), (100, GROUND_Y), 30, FLIP_CUT, 0, False, HERO),
)


def sunrise_bubble(clock: int) -> None:
    if clock < BUBBLE:
        return
    rise = min(8, (clock - BUBBLE) // 3)
    for dot, (x, y) in enumerate(((98, 128), (93, 118))):
        pyxel.circ(x, y, 2 + dot, BONE)
    pyxel.circ(84, 96, 14, BONE)
    pyxel.clip(70, 82, 29, 21)
    pyxel.circ(84, 108 - rise, 6, GOLD)
    pyxel.clip()
    pyxel.line(72, 103, 96, 103, RUST)


def vow(clock: int) -> None:
    mill_room((NIGHT, NIGHT, NIGHT, NIGHT))
    pyxel.circ(46, 52, 4, BONE)
    gears(0, CROWN_FALLEN)
    blit("Sack", 172, GROUND_Y, False, HERO)
    if clock < STANDS_UP:
        blit("Hob sit", 172, GROUND_Y - 18, True, HERO)
        capped("Hob sit", 172, GROUND_Y - 18, HERO)
    else:
        blit("Hob glad", 148, GROUND_Y, True, HERO)
        capped("Hob", 148, GROUND_Y, HERO)
    for move in PROMISE_MOVES:
        act(move, clock)
    sunrise_bubble(clock)


def corridor(clock: int) -> None:
    strips(THEMES[0], 0, clock)
    iron(210 - clock // 2, clock, RUN_FLIPS, False, FLOOR - KIT_TALL)
    kit_flipping(24 + clock * 2, clock, RUN_FLIPS, False, True)


def flipping(clock: int) -> None:
    if clock < FLIP_CUT:
        vow(clock)
    else:
        corridor(clock - FLIP_CUT)


INTRO = Cutscene(
    (
        Shot(
            190,
            sweeping,
            (),
            ("ROOM 6, THE MILL FLOOR.", "KIT SWEEPS. OUTSIDE, KIDS SKIP ROPE."),
            "T200 Q100 @3 V40 O5 L16 [C R8 C R8. R4]3",
        ),
        Shot(
            185,
            tripping,
            (),
            ("KIT NEVER COULD JUMP.", "THE OTHER MILLS SAID: NO THANKS."),
            "T150 Q100 @1 V44 O5 L16 [G R8. R4]3 @3 V80 O2 C4",
        ),
        Shot(
            220,
            welcomed,
            (),
            ("OLD MILLER HOB SAID: COME IN.", "HE TAUGHT HER EVERY GEAR BY NAME."),
            "T120 Q100 @0 V60 O4 L8 C E G4",
        ),
        Shot(
            200,
            chimes,
            (),
            ("HIS WHEEL HAS CHIMES. WHEN IT TURNS", "THE WHOLE VALLEY HEARS IT SING."),
            "T100 Q100 @0 V64 @ENV1{127,30,0} O6 L8 C4 E- G >C4",
        ),
        Shot(
            200,
            stopped,
            (),
            ("TOMORROW IS HARVEST BREAD DAY.", "AND THE CROWN GEAR HAS SLIPPED."),
            "T120 Q100 @3 V90 O2 @ENV1{127,40,0} L8 C R C+4",
        ),
        Shot(
            190,
            gnawing,
            (),
            ("THE MAWSPROCKET CHEWED IT LOOSE.", "NO WHEEL. NO FLOUR. NO BREAD."),
            "T120 Q100 @2 V110 O2 @ENV1{127,60,20} L16 CC+DD+E4",
        ),
        Shot(
            200,
            flipping,
            (),
            ("KIT PROMISED HOB: BY SUNRISE.", "SHE CANNOT JUMP. SHE CAN FALL UP."),
            "T240 Q100 @1 V80 O4 L32 CEG>CE",
        ),
    ),
    CAPTIONS_BELOW,
)
