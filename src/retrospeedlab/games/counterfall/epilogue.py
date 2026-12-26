import pyxel

from retrospeedlab.games.counterfall.cast import (
    CLOSE,
    FLOUR,
    HERO,
    LAB_INK,
    PROP,
    RUN_CYCLE,
    act,
    blit,
    capped,
    dust,
    hearts,
    notes,
    walk,
)
from retrospeedlab.games.counterfall.corridor import CEILING, FLOOR, KIT_TALL, iron, kit_flipping, strips
from retrospeedlab.games.counterfall.mill import (
    CROWN_HOME,
    DAWN,
    DAY,
    FLUME_Y,
    GROUND_Y,
    WHEEL_X,
    WHEEL_Y,
    gears,
    maw,
    mill_room,
    sparks,
    wheel_yard,
)
from retrospeedlab.games.counterfall.palette import BONE, CYAN, FOG, GOLD, NIGHT, RED, RUST
from retrospeedlab.games.counterfall.prologue import ROOM
from retrospeedlab.games.counterfall.themes import THEMES
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import (
    FRONT_DOOR_WIDTH,
    FRONT_DOOR_X,
    FRONT_DOOR_Y,
    QUAY_Y,
    draw_gear,
    draw_lab_front,
)

CROWN_AREA = 5
MAW_X, MAW_Y = 150, FLOOR - 34
KIT_FLIPS, IMPACT = (40,), 56
IRON_REST = MAW_Y - 26 - KIT_TALL
SMOKE_TRIP = 40
ROLL_FRAMES = 12
SIGH_EVERY, DRIP_EVERY = 64, 40
STILL_ANGLE = 12
RISES, KIT_RUNS = 64, (130, 176)
HOB_X, KIT_X = 162, 86
GIFT_HOB = 176
LIFTS, CAP_FLIES, CAP_LANDS = 50, 70, 104
HOPS = (116, 134)
LIGHT_ON, FRONT_DOOR_OPENS = 109, 84


def crash(clock: int) -> None:
    if IMPACT <= clock < IMPACT + 10:
        pyxel.camera(clock % 2 * 4 - 2, clock // 2 % 2 * 2 - 1)
    strips(THEMES[CROWN_AREA], CROWN_AREA, clock)
    sink = min(8, max(0, clock - IMPACT) // 3)
    maw(MAW_X, MAW_Y + sink, 2, 0 if clock >= IMPACT else 3 + clock // 6 % 2 * 3, NIGHT if clock >= IMPACT else RED)
    if clock < IMPACT:
        top = iron(MAW_X, clock, KIT_FLIPS, True, IRON_REST)
    else:
        top = IRON_REST + sink
        blit("Ballast", MAW_X, top + KIT_TALL, False, HERO)
    sparks(MAW_X - 20, MAW_Y - 24, clock - IMPACT)
    sparks(MAW_X + 20, MAW_Y - 20, clock - IMPACT - 3)
    for puff in range(3):
        rise = (clock - IMPACT + puff * SMOKE_TRIP // 3) % SMOKE_TRIP
        if clock >= IMPACT + 10:
            pyxel.dither(1 - rise / SMOKE_TRIP)
            pyxel.circ(MAW_X - 16 + puff * 16, top - rise, 3 + rise // 10, FOG)
            pyxel.dither(1.0)
    rolled = min(ROLL_FRAMES, max(0, clock - IMPACT - 20))
    if clock >= IMPACT + 20:
        draw_gear(MAW_X - 30 - rolled * 2, FLOOR - 25, 22, -rolled * 9, LAB_INK)
    kit_flipping(64, clock, KIT_FLIPS, True, False)
    if IMPACT <= clock < IMPACT + 3:
        pyxel.dither(0.5)
        pyxel.rect(0, CEILING, pyxel.width, FLOOR - CEILING, BONE)
        pyxel.dither(1.0)


def drip(clock: int) -> None:
    fall = clock % DRIP_EVERY
    pyxel.pset(WHEEL_X - 6, FLUME_Y + 6 + fall * fall // 12, CYAN)


def alone(clock: int) -> None:
    wheel_yard(DAWN, STILL_ANGLE, 0, False, clock)
    drip(clock)
    sigh = int(clock % SIGH_EVERY > SIGH_EVERY - 20)
    blit("Sack", HOB_X, GROUND_Y, False, HERO)
    blit("Hob sit", HOB_X, GROUND_Y - 18 + sigh, True, HERO)
    capped("Hob sit", HOB_X, GROUND_Y - 18 + sigh, HERO)


def spun(clock: int) -> int:
    return clock * clock // 60 if clock < 120 else 240 + (clock - 120) * 4


KIT_ARRIVES = walk(RUN_CYCLE, (-12, GROUND_Y), (128, GROUND_Y), KIT_RUNS)


def singing(clock: int) -> None:
    wheel_yard(DAWN, STILL_ANGLE + spun(clock), min(3, clock // 30), clock >= 8, clock)
    for source in range(3):
        notes(WHEEL_X - 24 + source * 24, WHEEL_Y - 44, clock - 40 - source * 16, 48)
    blit("Sack", HOB_X, GROUND_Y, False, HERO)
    if clock < RISES:
        blit("Hob sit", HOB_X, GROUND_Y - 18, True, HERO)
        capped("Hob sit", HOB_X, GROUND_Y - 18, HERO)
    else:
        blit("Hob glad", HOB_X + 22, GROUND_Y - clock // 10 % 2, True, HERO)
        capped("Hob", HOB_X + 22, GROUND_Y - clock // 10 % 2, HERO)
    if KIT_ARRIVES.shown(clock):
        act(KIT_ARRIVES, clock)
    elif clock >= KIT_ARRIVES.finish:
        blit("Kit stand", 128, GROUND_Y, False, HERO)


CAP_ARC = Move(
    ("Cap",),
    4,
    (GIFT_HOB, GROUND_Y - 13 * CLOSE - 10),
    (KIT_X, GROUND_Y - 14 * CLOSE),
    CAP_FLIES,
    CAP_LANDS,
    24,
    False,
    CLOSE,
)


def table(clock: int) -> None:
    pyxel.rect(108, 136, 44, 4, RUST)
    pyxel.line(108, 136, 151, 136, GOLD)
    for leg in (111, 146):
        pyxel.rect(leg, 140, 3, GROUND_Y - 140, RUST)
    for index, x in enumerate((119, 141)):
        blit("Loaf", x, 136, False, HERO)
        for step in range(5):
            sway = round(pyxel.sin((clock + step * 10) * 6 + index * 90) * 2)
            pyxel.pset(x + sway, 122 - step * 3, BONE)


def gift(clock: int) -> None:
    mill_room(DAY)
    gears(clock * 2, CROWN_HOME)
    table(clock)
    blit("Sack", 236, GROUND_Y, False, HERO)
    blit("Hob glad" if clock >= CAP_LANDS else "Hob", GIFT_HOB, GROUND_Y, True, CLOSE)
    if clock < CAP_FLIES:
        lift = min(10, max(0, clock - LIFTS) // 2)
        blit("Cap", GIFT_HOB, GROUND_Y - 13 * CLOSE - lift, False, CLOSE)
        if clock >= LIFTS:
            pyxel.rect(GIFT_HOB - 16, GROUND_Y - 13 * CLOSE - lift, 4, 18, BONE)
    act(CAP_ARC, clock)
    hop = 4 if any(start <= clock < start + 8 for start in HOPS) else 0
    blit("Kit stand", KIT_X, GROUND_Y - hop, False, CLOSE)
    if clock >= CAP_LANDS:
        capped("Kit", KIT_X, GROUND_Y - hop, CLOSE)
        hearts(KIT_X + 30, GROUND_Y - 56, clock - CAP_LANDS, HERO)
        dust(KIT_X, GROUND_Y - 14 * CLOSE, clock - CAP_LANDS, FLOUR)


HOME = walk(RUN_CYCLE, (-8, QUAY_Y), (128, QUAY_Y), (0, FRONT_DOOR_OPENS))


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, NIGHT)
    if HOME.shown(clock):
        x, y = HOME.place(clock)
        blit(HOME.name(clock), x, y, False, PROP)
        capped("Kit", x, y, PROP)


SINGING = Shot(
    220,
    singing,
    (),
    ("A CREAK. A CLUNK. THEN THE CHIMES.", "THE VALLEY HEARS THE MILL SING."),
    "T120 Q100 @3 V100 O2 @ENV1{127,20,0} L8 C R4 C4",
)
HOMECOMING = Shot(
    180,
    home,
    (),
    ("THE CROWN HANGS TRUE. BREAD DAY IS ON.", "NOBODY ASKS HER TO JUMP NOW."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            190,
            crash,
            (),
            ("THE IRON FALLS WHEN YOU FALL.", "THE MAWSPROCKET LETS GO OF THE GEAR."),
            "T120 Q100 @3 V127 O1 R4 R8 L16 C C O2 C8",
        ),
        Shot(
            180,
            alone,
            (),
            ("DAWN. HOB SITS BY THE STILL WHEEL.", "FIFTY YEARS. NEVER THIS QUIET."),
            "T150 Q100 @0 V36 O5 @ENV1{127,24,0} R8 L4 [G R R R]4",
        ),
        SINGING,
        Shot(
            210,
            gift,
            (),
            ("HOB TAKES OFF HIS MILLER'S CAP.", "HE PUTS IT ON KIT'S HEAD."),
            "T120 Q100 @0 V60 O5 L16 C E G >C4",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
