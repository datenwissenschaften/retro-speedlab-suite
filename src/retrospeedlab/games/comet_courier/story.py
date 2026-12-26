import pyxel

from retrospeedlab.games.comet_courier import codes
from retrospeedlab.games.comet_courier.backdrop import draw_backdrop
from retrospeedlab.games.comet_courier.hero import BLAZE_TRAIL, PALETTE_SIZE, RUN_CYCLE
from retrospeedlab.games.comet_courier.palette import BLACK, CLEAR_KEY, DUSK, GOLD, SLATE, WHITE
from retrospeedlab.games.comet_courier.props import (
    LAB_INK,
    RAIL_END,
    SOOT_INK,
    STREET_Y,
    asleep,
    bed,
    blanket,
    clock_tower,
    furnace,
    house,
    roof_row,
    silhouette,
    stairwell,
    stool,
    street,
)
from retrospeedlab.games.comet_courier.sheet import FONT, spot
from retrospeedlab.games.comet_courier.themes import THEMES, Theme
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CAPTIONS_BELOW, CaptionInk, Cutscene, Move, Shot
from retrospeedlab.games.shared.font import write
from retrospeedlab.games.shared.lab import (
    DOOR_WIDTH,
    DOOR_X,
    DOOR_Y,
    FLOOR_Y,
    FRONT_DOOR_WIDTH,
    FRONT_DOOR_X,
    FRONT_DOOR_Y,
    QUAY_Y,
    draw_bricks,
    draw_lab_front,
    draw_lab_room,
    draw_steam,
)

ROOM = 1
HERO, PROP = 2, 1
STRIDE = 4
CARRY, HELD_HIGH = (10, -5), (0, -34)
CAPTION_INK = CaptionInk(FONT, WHITE, DUSK, BLACK, GOLD, SLATE)
WAKE, SHOCKED, BOLT, GONE, DOOR_OPENS = 30, 48, 72, 112, 100
ROOF_SCROLL, GAP = 4, (352, 400)
TRAIL_GAP = 10
EYES_OPEN, SHAKE_ENDS, BLINK = 70, 84, 26
LETTERS, LETTER_TRIP = 4, 200
MAW_X, MAW_Y = 176, 132
DOOR_SWINGS, JOY = 40, 96
LIGHT_ON, FRONT_DOOR_OPENS = 88, 66
SKYLINE_LIFT = 44


def hero(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], hop: int) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], hop, False, HERO)


def prop(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], hop: int) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], hop, False, PROP)


def holding(move: Move, offset: tuple[int, int]) -> Move:
    start = (move.start[0] + offset[0], move.start[1] + offset[1])
    end = (move.end[0] + offset[0], move.end[1] + offset[1])
    return Move(("Parcel",), STRIDE, start, end, move.begin, move.finish, move.hop, False, PROP)


def with_parcel(moves: tuple[Move, ...], offset: tuple[int, int]) -> tuple[Move, ...]:
    return tuple(each for move in moves for each in (move, holding(move, offset)))


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def showing(moves: tuple[Move, ...], clock: int) -> Move | None:
    return next((move for move in moves if move.shown(clock) and move.scale == HERO), None)


ROOM_MOVES = (
    prop(("Alarm clock", "Alarm clock ring"), (114, 150), (114, 150), (0, BOLT), 0),
    prop(("Alarm clock",), (114, 150), (114, 150), (BOLT, 150), 0),
    hero(("Pip jump",), (44, 146), (72, FLOOR_Y), (WAKE, SHOCKED), 30),
    hero(("Pip hurt",), (72, FLOOR_Y), (72, FLOOR_Y), (SHOCKED, BOLT), 0),
    hero(RUN_CYCLE, (72, FLOOR_Y), (168, FLOOR_Y), (BOLT, GONE), 0),
)


def room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    if clock >= DOOR_OPENS:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, BLACK)
    bed()
    stool()
    if clock < WAKE:
        asleep(clock)
    blanket()
    if SHOCKED <= clock < BOLT:
        write(FONT, 70, 118 - clock % 4 // 2, "!", GOLD, 2)


SLIDE = hero(("Pip dash",), (14, 54), (RAIL_END[0] - 12, RAIL_END[1] - 6), (0, 56), 0)
STAIR_MOVES = (
    SLIDE,
    hero(("Pip jump",), SLIDE.end, (214, FLOOR_Y), (56, 68), 12),
    hero(("Pip idle",), (214, FLOOR_Y), (214, FLOOR_Y), (68, 86), 0),
    prop(("Parcel",), (224, 150), (224, 150), (0, 80), 0),
    prop(("Parcel",), (224, 150), (224, FLOOR_Y - 5), (80, 86), 8),
    *with_parcel((hero(RUN_CYCLE, (214, FLOOR_Y), (300, FLOOR_Y), (86, 130), 0),), CARRY),
)


def stairs(clock: int) -> None:
    stairwell()
    if not SLIDE.shown(clock):
        return
    x, y = SLIDE.place(clock)
    for line in range(4):
        reach = 10 + line * 6 + clock % 3 * 2
        pyxel.line(x - reach - 14, y - 22 - line * 4, x - 14, y - 14 - line * 4, (WHITE, GOLD)[line % 2])


ROOF_MOVES = with_parcel(
    (
        hero(RUN_CYCLE, (100, STREET_Y), (100, STREET_Y), (0, 56), 0),
        hero(("Pip jump",), (100, STREET_Y), (100, STREET_Y), (56, 80), 40),
        hero(RUN_CYCLE, (100, STREET_Y), (140, STREET_Y), (80, 140), 0),
    ),
    CARRY,
)


def trail(moves: tuple[Move, ...], clock: int) -> None:
    move = showing(moves, clock)
    if move is None:
        return
    x, y = move.place(clock)
    for image, color in reversed(list(enumerate(BLAZE_TRAIL, start=1))):
        for source in range(PALETTE_SIZE):
            pyxel.pal(source, color)
        blit(move.name(clock), x - image * TRAIL_GAP, y, False, HERO)
    pyxel.pal()


def skyline(theme: Theme, scroll: int, clock: int) -> None:
    pyxel.cls(theme.sky[0])
    pyxel.camera(0, SKYLINE_LIFT)
    draw_backdrop(theme, scroll, clock)
    pyxel.camera()


def rooftops(clock: int) -> None:
    theme = THEMES[0]
    skyline(theme, clock * 2, clock)
    clock_tower(222 - clock // 2)
    chimney = 24 - clock * 3
    pyxel.rect(chimney, 120, 18, STREET_Y - 120, LAB_INK.brick)
    draw_steam(chimney + 9, 114, clock, LAB_INK)
    pyxel.rect(0, STREET_Y, pyxel.width, pyxel.height - STREET_Y, BLACK)
    roof_row(clock * ROOF_SCROLL, GAP)
    trail(ROOF_MOVES, clock)


FORGE_MOVES = with_parcel(
    (
        hero(("Pip idle", "Pip idle 2"), (40, FLOOR_Y), (40, FLOOR_Y), (0, EYES_OPEN), 0),
        hero(("Pip hurt",), (40, FLOOR_Y), (26, FLOOR_Y), (EYES_OPEN, SHAKE_ENDS), 12),
        hero(("Pip idle",), (26, FLOOR_Y), (26, FLOOR_Y), (SHAKE_ENDS, 120), 0),
        hero(("Pip dash",), (26, FLOOR_Y), (170, FLOOR_Y), (120, 150), 0),
    ),
    CARRY,
)


def letters(clock: int) -> None:
    placement = spot("Letter")
    for letter in range(LETTERS):
        trip = (clock * 2 + letter * LETTER_TRIP // LETTERS) % LETTER_TRIP
        x = -8 + (MAW_X + 24) * trip // LETTER_TRIP
        y = (
            44
            + letter * 10
            + (MAW_Y - 44 - letter * 10) * trip // LETTER_TRIP
            - 30 * trip * (LETTER_TRIP - trip) // LETTER_TRIP**2
        )
        pyxel.blt(x, y, placement.bank, placement.x, placement.y, 8, 8, CLEAR_KEY)


def forge_room(hot: bool, clock: int) -> None:
    pyxel.cls(BLACK)
    draw_bricks(SOOT_INK, 0, 0, pyxel.width, FLOOR_Y)
    furnace(hot, clock)
    pyxel.rect(0, FLOOR_Y, pyxel.width, pyxel.height - FLOOR_Y, BLACK)
    pyxel.line(0, FLOOR_Y, pyxel.width, FLOOR_Y, SLATE)


def forge(clock: int) -> None:
    if EYES_OPEN <= clock < SHAKE_ENDS:
        pyxel.camera(clock % 2 * 4 - 2, clock // 2 % 2 * 2 - 1)
    forge_room(True, clock)
    silhouette(clock >= EYES_OPEN and clock % BLINK > 2, MAW_X, MAW_Y)
    letters(clock)


INTRO = Cutscene(
    (
        Shot(150, room, ROOM_MOVES, ("6:58. THE PARCEL GOES AT 7:00.",), "T240 Q100 @1 V56 O6 L32 [C O5 A O6]16"),
        Shot(
            150,
            stairs,
            STAIR_MOVES,
            ("ONE PARCEL. ONE BIRTHDAY. NO BRAKES.",),
            "T240 Q100 @3 V64 O5 @GLI1{-2400,90} C2",
        ),
        Shot(140, rooftops, ROOF_MOVES, ("THE ROOFS ARE THE SHORT WAY.",), "T200 Q100 @1 V72 O4 L32 CEG>CEG>C8"),
        Shot(
            160,
            forge,
            FORGE_MOVES,
            ("SOMETHING IN THE FORGE EATS THE POST.",),
            "T120 Q100 @3 V120 O1 @ENV1{127,90,30} C1",
        ),
    ),
    CAPTIONS_BELOW,
)

HIGH_MOVES = with_parcel(
    (
        hero(("Pip idle",), (96, FLOOR_Y), (96, FLOOR_Y), (0, 36), 0),
        hero(("Pip jump",), (96, FLOOR_Y), (96, FLOOR_Y), (36, 56), 20),
        hero(("Pip idle",), (96, FLOOR_Y), (96, FLOOR_Y), (56, 76), 0),
        hero(("Pip jump",), (96, FLOOR_Y), (96, FLOOR_Y), (76, 96), 20),
        hero(("Pip idle", "Pip idle 2"), (96, FLOOR_Y), (96, FLOOR_Y), (96, 140), 0),
    ),
    HELD_HIGH,
)


def cold_forge(clock: int) -> None:
    forge_room(False, clock)
    placement = spot("Ironmaw stunned")
    pyxel.blt(MAW_X, MAW_Y + 4, placement.bank, placement.x, placement.y, 32, 32, CLEAR_KEY)
    move = showing(HIGH_MOVES, clock)
    if move is None:
        return
    x, y = move.place(clock)
    sparkle = spot("Sparkle" if clock // 6 % 2 else "Sparkle fading")
    for corner in range(4):
        dx, dy = (-14, -16, 12, 10)[corner], (-44, -26, -42, -24)[corner]
        pyxel.blt(x + dx, y + dy, sparkle.bank, sparkle.x, sparkle.y, 8, 8, CLEAR_KEY)


DOOR_MOVES = (
    *with_parcel((hero(("Pip idle", "Pip idle 2"), (150, STREET_Y), (150, STREET_Y), (0, 76), 0),), CARRY),
    prop(("Cake", "Cake flicker"), (196, 150), (196, 150), (DOOR_SWINGS + 4, 140), 0),
    prop(("Parcel",), (160, STREET_Y - 5), (182, 150), (76, 92), 14),
    prop(("Parcel",), (182, 150), (182, 150), (92, 140), 0),
    hero(("Pip idle",), (150, STREET_Y), (150, STREET_Y), (76, JOY), 0),
    hero(("Pip jump",), (150, STREET_Y), (150, STREET_Y), (JOY, 116), 24),
    Move(RUN_CYCLE, STRIDE, (150, STREET_Y), (30, STREET_Y), 116, 140, 0, True, HERO),
)


def doorstep(clock: int) -> None:
    theme = THEMES[0]
    skyline(theme, 40, clock)
    street()
    house(clock >= DOOR_SWINGS, clock)
    mailbox = spot("Mailbox goal")
    pyxel.blt(220, STREET_Y - 32, mailbox.bank, mailbox.x, mailbox.y, 16, 32, CLEAR_KEY)
    heart = spot("Heart")
    for beat in range(3):
        rise = clock - JOY - beat * 12
        if rise > 0:
            wobble = round(pyxel.sin(rise * 8) * 5)
            pyxel.blt(186 + wobble, 140 - rise, heart.bank, heart.x, heart.y, 8, 8, CLEAR_KEY)


HOME_MOVES = (Move(RUN_CYCLE, 6, (-8, QUAY_Y), (128, QUAY_Y), 0, 74, 0, False, PROP),)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, BLACK)


OUTRO = Cutscene(
    (
        Shot(140, cold_forge, HIGH_MOVES, ("DELIVERED. NOT EVEN SINGED.",), "T240 Q100 @1 V80 O5 L32 CEG>CEG>C4"),
        Shot(140, doorstep, DOOR_MOVES, ("HAPPY BIRTHDAY, MRS ODD.",), "T240 Q60 @3 V110 O2 L16 CC R8 CC"),
        Shot(140, home, HOME_MOVES, ("FURNACE COLD. PIP CLOCKS OFF.",), "T100 Q100 @0 V64 O5 L4 EC"),
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
