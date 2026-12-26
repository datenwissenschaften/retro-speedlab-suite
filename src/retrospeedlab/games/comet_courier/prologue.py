import pyxel

from retrospeedlab.games.comet_courier.backdrop import draw_backdrop
from retrospeedlab.games.comet_courier.cast import (
    CARRY,
    HERO,
    PROP,
    act,
    blit,
    hero,
    later,
    showing,
    with_parcel,
)
from retrospeedlab.games.comet_courier.hero import BLAZE_TRAIL, PALETTE_SIZE, RUN_CYCLE
from retrospeedlab.games.comet_courier.palette import (
    BLACK,
    BROWN,
    CLEAR_KEY,
    COMET,
    EMBER,
    GOLD,
    RED,
    ROSE,
    SKIN,
    WHITE,
)
from retrospeedlab.games.comet_courier.props import (
    BRIDGE_Y,
    COTTAGE_LEFT,
    COTTAGE_TOP,
    COTTAGE_WIDTH,
    DAWN_INK,
    FORGE_INK,
    LAB_INK,
    NIGHTSTAND_TOP,
    RAIL_END,
    STREET_Y,
    WORKS_BANK,
    WORKS_LEFT,
    WORKS_RIGHT,
    asleep,
    bed,
    blanket,
    canal,
    clock_tower,
    cottage,
    flames,
    forge_room,
    forge_works,
    house,
    nightstand,
    roof_row,
    silhouette,
    stairwell,
    street,
)
from retrospeedlab.games.comet_courier.sheet import FONT, spot
from retrospeedlab.games.comet_courier.station import draw_train, platform
from retrospeedlab.games.comet_courier.themes import THEMES, Theme
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Move, Shot
from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.shared.lab import (
    DOOR_WIDTH,
    DOOR_X,
    DOOR_Y,
    FLOOR_Y,
    draw_lab_room,
    draw_pipe,
    draw_steam,
)

ROOM = 1
DUSK_THEME, DAY_THEME = THEMES[0], THEMES[3]
SKYLINE_LIFT = 44
GLINT_EVERY = 40
CARD_LEFT, CARD_TOP, CARD_WIDTH, CARD_HEIGHT, CARD_SETTLES = 64, 20, 128, 164, 24
GREETING = "HAPPY BIRTHDAY"
BALLOONS = ((88, 30, ROSE), (168, 26, GOLD), (106, 22, COMET), (150, 34, EMBER))
CONFETTI = 14
TRAIN_START, TRAIN_PULL = -24, 200
WALKED_IN, SHAKE, SHAKEN, VOW = 36, 56, 96, 110
WAKE, SHOCKED, BOLT, GRAB, GONE, DOOR_OPENS = 30, 48, 72, 97, 112, 104
CLOCK_SPOT, PARCEL_SPOT = (116, 148), (138, 149)
ROOF_CUT, ROOF_SCROLL, GAP = 80, 4, (352, 400)
TRAIL_GAP = 10
EYES_OPEN, SHAKE_ENDS, BLINK = 70, 84, 26
LETTERS, LETTER_TRIP, FALL, LASH, PULL = 3, 210, 140, 16, 44
LETTER_DROP, LETTER_SWAY = 64, 6
MAW_X, MAW_Y = 176, 132
CHUTE_X, CHUTE_BOTTOM, CHUTE_WIDTH = 64, 30, 16
CHUTE_SIGN = "POST"
PATH_FROM, PATH_EVERY, PATH_SPEED = 60, 6, 2
STOPS, LOOKS, VOWS = 40, 110, 150
HEART_BOB = 3
# I4 is last week: a sepia wash in a dark frame, so it reads as a flashback.
MEMORY_FRAME, SEPIA_WASH = 6, 0.375


def skyline(theme: Theme, scroll: int, clock: int) -> None:
    pyxel.cls(theme.sky[0])
    pyxel.camera(0, SKYLINE_LIFT)
    draw_backdrop(theme, scroll, clock)
    pyxel.camera()


def glint(x: int, y: int, clock: int) -> None:
    if clock % GLINT_EVERY < GLINT_EVERY // 2:
        blit("Sparkle" if clock % GLINT_EVERY < GLINT_EVERY // 4 else "Sparkle fading", x, y, False, PROP)


def night(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    bed()
    nightstand()
    asleep(clock)
    blanket()
    blit("Alarm clock", 112, NIGHTSTAND_TOP + 2, False, PROP)
    blit("Parcel", 130, NIGHTSTAND_TOP + 3, False, PROP)
    blit("Card", 141, NIGHTSTAND_TOP + 1, False, PROP)
    glint(143, NIGHTSTAND_TOP - 6, clock)


def balloon(x: int, y: int, color: int, clock: int) -> None:
    sway = round(pyxel.sin(clock * 3 + x * 7) * 3)
    pyxel.line(x + sway, y + 9, x, y + 30, BLACK)
    pyxel.elli(x + sway - 7, y - 9, 14, 18, color)
    pyxel.pset(x + sway - 3, y - 4, WHITE)
    pyxel.tri(x + sway - 2, y + 10, x + sway + 2, y + 10, x + sway, y + 7, color)


def card(clock: int) -> None:
    pyxel.cls(BROWN)
    for y in range(6, pyxel.height, 14):
        pyxel.line(0, y, pyxel.width, y + y % 5 - 2, BLACK)
    lift = max(0, CARD_SETTLES - clock)
    top = CARD_TOP + lift * lift // 3
    pyxel.dither(0.5)
    pyxel.rect(CARD_LEFT + 5, top + 5, CARD_WIDTH, CARD_HEIGHT, BLACK)
    pyxel.dither(1.0)
    pyxel.rect(CARD_LEFT, top, CARD_WIDTH, CARD_HEIGHT, WHITE)
    pyxel.rect(CARD_LEFT + CARD_WIDTH - 6, top, 6, CARD_HEIGHT, SKIN)
    pyxel.rectb(CARD_LEFT, top, CARD_WIDTH, CARD_HEIGHT, BLACK)
    for x in range(CARD_LEFT + 6, CARD_LEFT + CARD_WIDTH - 8, 8):
        pyxel.pset(x, top + 4, ROSE)
        pyxel.pset(x, top + CARD_HEIGHT - 5, ROSE)
    for confetti in range(CONFETTI):
        x = CARD_LEFT + 8 + confetti * 37 % (CARD_WIDTH - 20)
        y = top + 10 + (clock + confetti * 23) % (CARD_HEIGHT - 20)
        pyxel.rect(x, y, 2, 2, (ROSE, GOLD, EMBER, RED)[confetti % 4])
    pyxel.rect(CARD_LEFT + 2, top + 68, CARD_WIDTH - 10, 13, WHITE)
    for x, y, color in BALLOONS:
        balloon(x, top + y, color, clock)
    write(FONT, (pyxel.width - text_width(GREETING, 1)) // 2, top + 72, GREETING, RED, 1)
    ninety = spot("Ninety")
    pyxel.blt(
        128 - ninety.width // 2,
        top + 112 - ninety.height // 2,
        ninety.bank,
        ninety.x,
        ninety.y,
        16,
        10,
        CLEAR_KEY,
        scale=5,
    )
    for x in (CARD_LEFT + 14, CARD_LEFT + CARD_WIDTH - 22):
        blit("Heart", x, top + CARD_HEIGHT - 8, False, PROP)
    glint(174, top + 98, clock)


def station(clock: int) -> None:
    skyline(DUSK_THEME, 30, clock)
    draw_train(TRAIN_START + clock * clock // TRAIN_PULL, clock)
    platform()


PROMISE_MOVES = (
    hero(RUN_CYCLE, (-10, STREET_Y), (154, STREET_Y), (0, WALKED_IN), 0),
    hero(("Pip idle", "Pip idle 2"), (154, STREET_Y), (154, STREET_Y), (WALKED_IN, VOW), 0),
    hero(("Pip promise",), (154, STREET_Y), (154, STREET_Y), (VOW, 180), 0),
)


def memory_frame() -> None:
    for inset in range(MEMORY_FRAME):
        pyxel.dither(1.0 if inset < MEMORY_FRAME // 2 else 0.5)
        pyxel.rectb(inset, inset, pyxel.width - 2 * inset, CAPTIONS_BELOW - 2 * inset, BLACK)
    pyxel.dither(1.0)


def memory(clock: int) -> None:
    promise(clock)
    pyxel.dither(SEPIA_WASH)
    pyxel.rect(0, 0, pyxel.width, CAPTIONS_BELOW, BROWN)
    pyxel.dither(1.0)
    memory_frame()


def promise(clock: int) -> None:
    skyline(DAY_THEME, 40, clock)
    street()
    house(True, clock)
    face = "Mrs Odd reach" if SHAKE <= clock < SHAKEN else "Mrs Odd glad" if clock >= VOW + 20 else "Mrs Odd"
    blit(face, 188, STREET_Y, True, HERO)
    for move in PROMISE_MOVES:
        act(move, clock)
    if SHAKE <= clock < SHAKEN:
        pyxel.rect(166, 154 + clock // 6 % 2 * 2, 8, 4, SKIN)
    heart = spot("Heart")
    for beat in range(3):
        rise = clock - VOW - beat * 14
        if 0 < rise < 60:
            sway = round(pyxel.sin(rise * 8) * 4)
            pyxel.blt(166 + sway, 128 - rise, heart.bank, heart.x, heart.y, 8, 8, CLEAR_KEY)


ALARM_MOVES = (
    hero(("Pip jump",), (44, 146), (72, FLOOR_Y), (WAKE, SHOCKED), 30),
    hero(("Pip hurt",), (72, FLOOR_Y), (72, FLOOR_Y), (SHOCKED, BOLT), 0),
    hero(RUN_CYCLE, (72, FLOOR_Y), (138, FLOOR_Y), (BOLT, GRAB), 0),
    *with_parcel((hero(RUN_CYCLE, (138, FLOOR_Y), (168, FLOOR_Y), (GRAB, GONE), 0),), CARRY),
)


def alarm(clock: int) -> None:
    draw_lab_room(ROOM, DAWN_INK, clock)
    if clock >= DOOR_OPENS:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, BLACK)
    bed()
    nightstand()
    if clock < WAKE:
        asleep(clock)
    blanket()
    ringing = clock < BOLT and clock // 4 % 2
    blit("Alarm clock ring" if ringing else "Alarm clock", *CLOCK_SPOT, False, HERO)
    if clock < GRAB:
        blit("Parcel", *PARCEL_SPOT, False, PROP)
    if SHOCKED <= clock < BOLT:
        write(FONT, 70, 118 - clock % 4 // 2, "!", GOLD, 2)


SLIDE = hero(("Pip dash",), (14, 54), (RAIL_END[0] - 12, RAIL_END[1] - 6), (0, 56), 0)
ROOF_MOVES = with_parcel(
    (
        hero(RUN_CYCLE, (100, STREET_Y), (100, STREET_Y), (0, 56), 0),
        hero(("Pip jump",), (100, STREET_Y), (100, STREET_Y), (56, 80), 40),
        hero(RUN_CYCLE, (100, STREET_Y), (140, STREET_Y), (80, 120), 0),
    ),
    CARRY,
)
DASH_MOVES = (
    *with_parcel(
        (
            SLIDE,
            hero(("Pip jump",), SLIDE.end, (214, FLOOR_Y), (56, 68), 12),
            hero(RUN_CYCLE, (214, FLOOR_Y), (280, FLOOR_Y), (68, ROOF_CUT), 0),
        ),
        CARRY,
    ),
    *later(ROOF_MOVES, ROOF_CUT),
)


def stairs(clock: int) -> None:
    stairwell()
    if not SLIDE.shown(clock):
        return
    x, y = SLIDE.place(clock)
    for line in range(4):
        reach = 10 + line * 6 + clock % 3 * 2
        pyxel.line(x - reach - 14, y - 22 - line * 4, x - 14, y - 14 - line * 4, (WHITE, GOLD)[line % 2])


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


def rooftops(clock: int) -> None:
    skyline(DUSK_THEME, clock * 2, clock)
    clock_tower(222 - clock // 2)
    chimney = 24 - clock * 3
    pyxel.rect(chimney, 120, 18, STREET_Y - 120, LAB_INK.brick)
    draw_steam(chimney + 9, 114, clock, LAB_INK)
    pyxel.rect(0, STREET_Y, pyxel.width, pyxel.height - STREET_Y, BLACK)
    roof_row(clock * ROOF_SCROLL, GAP)
    trail(ROOF_MOVES, clock)


def dash(clock: int) -> None:
    if clock < ROOF_CUT:
        stairs(clock)
    else:
        rooftops(clock - ROOF_CUT)


ACROSS_MOVES = with_parcel(
    (
        hero(RUN_CYCLE, (-10, STREET_Y), (46, STREET_Y), (0, STOPS), 0),
        hero(("Pip idle", "Pip idle 2"), (46, STREET_Y), (46, STREET_Y), (STOPS, LOOKS), 0),
        hero(("Pip jump",), (46, STREET_Y), (46, STREET_Y), (LOOKS, LOOKS + 16), 10),
        hero(("Pip idle", "Pip idle 2"), (46, STREET_Y), (46, STREET_Y), (LOOKS + 16, VOWS), 0),
        hero(("Pip promise",), (46, STREET_Y), (46, STREET_Y), (VOWS, 200), 0),
    ),
    CARRY,
)


def route_dots(clock: int) -> None:
    reach = WORKS_BANK - 4 + (clock - PATH_FROM) * PATH_SPEED
    door = COTTAGE_LEFT + COTTAGE_WIDTH - 9
    for x in range(WORKS_BANK - 4, min(reach, door), PATH_EVERY):
        if not WORKS_LEFT + 4 <= x < WORKS_RIGHT - 4:
            pyxel.rect(x, BRIDGE_Y - 3, 3, 2, GOLD)


def across(clock: int) -> None:
    skyline(DUSK_THEME, 60, clock)
    roof_row(0, (WORKS_BANK, pyxel.width + 16))
    canal(clock)
    forge_works(clock)
    cottage(clock)
    route_dots(clock)
    bob = round(pyxel.sin(clock * 6) * HEART_BOB)
    blit("Heart", COTTAGE_LEFT + COTTAGE_WIDTH // 2, COTTAGE_TOP - 34 + bob, False, PROP)


FORGE_MOVES = with_parcel(
    (
        hero(("Pip idle", "Pip idle 2"), (40, FLOOR_Y), (40, FLOOR_Y), (0, EYES_OPEN), 0),
        hero(("Pip hurt",), (40, FLOOR_Y), (26, FLOOR_Y), (EYES_OPEN, SHAKE_ENDS), 12),
        hero(("Pip idle",), (26, FLOOR_Y), (26, FLOOR_Y), (SHAKE_ENDS, 112), 0),
        hero(("Pip promise",), (26, FLOOR_Y), (26, FLOOR_Y), (112, 150), 0),
        hero(("Pip dash",), (26, FLOOR_Y), (170, FLOOR_Y), (150, 186), 0),
    ),
    CARRY,
)


def chute() -> None:
    left = CHUTE_X - CHUTE_WIDTH // 2
    draw_pipe(FORGE_INK, left, 0, CHUTE_WIDTH, CHUTE_BOTTOM)
    pyxel.rect(left - 3, CHUTE_BOTTOM, CHUTE_WIDTH + 6, 5, GOLD)
    pyxel.rect(left, CHUTE_BOTTOM + 3, CHUTE_WIDTH, 2, BLACK)
    plate = text_width(CHUTE_SIGN, 1) + 4
    pyxel.rect(CHUTE_X - plate // 2, 10, plate, 9, BLACK)
    write(FONT, CHUTE_X - plate // 2 + 2, 11, CHUTE_SIGN, GOLD, 1)


def between(start: tuple[int, int], end: tuple[int, int], done: int, span: int) -> tuple[int, int]:
    return start[0] + (end[0] - start[0]) * done // span, start[1] + (end[1] - start[1]) * done // span


def tongue(mouth: tuple[int, int], tip: tuple[int, int]) -> None:
    for lift, color in ((-2, RED), (2, RED), (-1, EMBER), (1, EMBER), (0, GOLD)):
        pyxel.line(mouth[0], mouth[1] + lift, tip[0], tip[1] + lift, color)
    pyxel.circ(*tip, 3, RED)
    pyxel.circ(*tip, 1, GOLD)


def letters(clock: int) -> None:
    mouth, grab = (MAW_X + 16, MAW_Y + 18), (CHUTE_X, CHUTE_BOTTOM + 10 + LETTER_DROP)
    for letter in range(LETTERS):
        trip = (clock + letter * LETTER_TRIP // LETTERS) % LETTER_TRIP
        if trip < FALL:
            sway = round(pyxel.sin(trip * 9) * LETTER_SWAY * (FALL - trip) / FALL)
            blit("Letter", CHUTE_X + sway, CHUTE_BOTTOM + 10 + LETTER_DROP * trip // FALL, False, PROP)
        elif trip < FALL + LASH:
            tongue(mouth, between(mouth, grab, trip - FALL, LASH))
            blit("Letter", *grab, False, PROP)
        elif trip < FALL + LASH + PULL:
            pulled = trip - FALL - LASH
            tip = between(grab, mouth, pulled, PULL)
            tongue(mouth, tip)
            blit("Flame" if pulled >= PULL * 3 // 4 else "Letter", *tip, False, PROP)


def forge(clock: int) -> None:
    if EYES_OPEN <= clock < SHAKE_ENDS:
        pyxel.camera(clock % 2 * 4 - 2, clock // 2 % 2 * 2 - 1)
    forge_room(1.0, clock)
    if clock < EYES_OPEN:
        silhouette(clock % BLINK > 2 and clock > EYES_OPEN // 2, MAW_X, MAW_Y)
    else:
        maw = spot("Ironmaw stomp 1" if clock // 12 % 2 else "Ironmaw stomp 2")
        pyxel.blt(MAW_X, MAW_Y, maw.bank, maw.x, maw.y, maw.width, maw.height, CLEAR_KEY)
    flames(1.0, clock)
    chute()
    letters(clock)


INTRO = Cutscene(
    (
        Shot(
            180,
            night,
            (),
            ("EVERY MORNING, PIP CARRIES THE POST.", "TODAY SHE CARRIES A PROMISE."),
            "T150 Q100 @0 V48 O6 L16 E R G R >C4",
        ),
        Shot(
            170,
            card,
            (),
            ("MRS ODD TURNS 90 TODAY.", "HER GRANDSON OSKAR LIVES FAR AWAY."),
            "T240 Q100 @1 V56 O6 L32 C E G B >C8",
        ),
        Shot(
            190,
            station,
            (),
            ("HE COULD NOT COME HOME. SO HE SENT", "HIS MUSIC BOX: HER OLD LULLABY."),
            "T150 Q100 @0 V100 O5 L8 A4. F+2 R8 @3 V36 O3 L16 [C R8.]4",
        ),
        Shot(
            180,
            memory,
            (),
            ("LAST WEEK PIP PROMISED: ON HER STEP", "BY 7:00, BEFORE SHE POURS HER TEA."),
            "T140 Q100 @0 V80 O5 L4 E C",
        ),
        Shot(
            160,
            alarm,
            ALARM_MOVES,
            ("6:55. PIP OVERSLEPT.", "FIVE MINUTES TO KEEP A PROMISE."),
            "T240 Q100 @1 V56 O6 L32 [C O5 A O6]16",
        ),
        Shot(
            200,
            dash,
            DASH_MOVES,
            ("FIVE STOPS ON THE ROUND FIRST.", "NO BRAKES. THE ROOFS ARE QUICKER."),
            "T240 Q100 @3 V64 O5 @GLI1{-2400,90} C2",
        ),
        Shot(
            180,
            across,
            ACROSS_MOVES,
            ("MRS ODD LIVES BEHIND THE FORGE WORKS.", "THE ONLY WAY IS THROUGH IT."),
            "T120 Q100 @3 V72 O2 @ENV1{127,20,0} L8 C R4 C",
        ),
        Shot(
            190,
            forge,
            FORGE_MOVES,
            ("IRONMAW, THE FURNACE BEAST, EATS POST.", "NOT THIS ONE. NOT TODAY."),
            "T120 Q100 @3 V120 O1 @ENV1{127,90,30} C1",
        ),
    ),
    CAPTIONS_BELOW,
)
