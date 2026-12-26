import pyxel

from retrospeedlab.games.blinkwisp.cast import PROP, WALK, blit, notes, wisp
from retrospeedlab.games.blinkwisp.fen_home import curtains, leaning, sill, wall, window
from retrospeedlab.games.blinkwisp.nightscape import LAB_INK, keep, lamp_glow, night_sky
from retrospeedlab.games.blinkwisp.palette import BONE, DUSK, GOLD, INK, MIST, STONE
from retrospeedlab.games.blinkwisp.prologue import ROOM
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

LAMP_X, LAMP_TOP, LEDGE_Y = 140, 92, 122
LEDGE_LEFT, LEDGE_RIGHT = 76, 200
TURNS, AT_LAMP, LAMP_STEP = 50, 100, (126, LEDGE_Y)
BLAZE_MOVES = (
    Move(("Nell down",), 4, (100, LEDGE_Y), (100, LEDGE_Y), 0, TURNS, 0, False, 2),
    Move(WALK, 6, (100, LEDGE_Y), LAMP_STEP, TURNS, AT_LAMP, 0, False, 2),
    Move(("Nell up", "Nell up step"), 10, LAMP_STEP, (LAMP_STEP[0], LEDGE_Y - 6), AT_LAMP, 170, 0, False, 2),
    Move(("Gloam Moth open", "Gloam Moth closed"), 6, (184, 132), (300, 76), 24, 170, 30, False, 2),
)
DARK_WINDOW, DARK_SIZE = (64, 56), (128, 100)
GLANCE, BLINK_EVERY = (96, 132), 52
FEN_WINDOW, FEN_SIZE, FEN_SILL = (20, 92), (84, 64), 156
HILL_X, HILL_TOP, BLOOMS, YAWNS = 198, 76, 30, 170
TORCH_X, TORCH_Y, FLASHES, FLASH_FRAMES, ANSWER = 82, 144, (56, 84, 112), 14, 150
HOME_MOVES = (Move(WALK, 6, (-8, QUAY_Y), (128, QUAY_Y), 0, 84, 0, False, PROP),)
DOOR_OPENS, LIGHT_ON, POCKET = 84, 109, 76


def blaze(clock: int) -> None:
    night_sky(clock, 200)
    keep(LAMP_X, LAMP_TOP, 260, 0, clock)
    for side in (LEDGE_LEFT, LEDGE_RIGHT):
        pyxel.line(side + 4, LEDGE_Y + 6, LAMP_X, LEDGE_Y + 34, STONE)
    for post in range(LEDGE_LEFT, LEDGE_RIGHT + 1, 13):
        pyxel.rect(post, LEDGE_Y - 9, 2, 9, STONE)
    pyxel.line(LEDGE_LEFT, LEDGE_Y - 9, LEDGE_RIGHT + 1, LEDGE_Y - 9, MIST)
    pyxel.rect(LEDGE_LEFT - 4, LEDGE_Y, LEDGE_RIGHT - LEDGE_LEFT + 10, 6, STONE)
    pyxel.line(LEDGE_LEFT - 4, LEDGE_Y, LEDGE_RIGHT + 5, LEDGE_Y, BONE)
    wisp(LAMP_X, LAMP_TOP + 14 + clock // 20 % 2, clock, PROP)


def waiting(clock: int) -> None:
    left, top = DARK_WINDOW
    pyxel.cls(INK)
    wall(0, 40, pyxel.width, pyxel.height)
    window(left, top, DARK_SIZE, INK)
    glancing = GLANCE[0] <= clock < GLANCE[1]
    face = "Fen look" if glancing else "Fen sleepy" if clock % BLINK_EVERY < 6 else "Fen awake"
    leaning(face, left + 64, top + DARK_SIZE[1], 1 if clock // 60 % 3 == 2 else 0)
    curtains(left, top, DARK_SIZE)
    sill(left, top + DARK_SIZE[1], DARK_SIZE[0])


def hillside(clock: int, light: float) -> None:
    night_sky(clock, 200)
    keep(HILL_X, HILL_TOP, 200, light, clock)
    left, top = FEN_WINDOW
    wall(0, 72, 124, pyxel.height)
    pyxel.tri(-8, 72, 132, 72, 62, 44, INK)
    window(left, top, FEN_SIZE, DUSK)
    pyxel.dither(0.3 * light)
    pyxel.rect(left, top, FEN_SIZE[0], FEN_SIZE[1], GOLD)
    pyxel.dither(1.0)


def bloom(clock: int) -> None:
    hillside(clock, min(1.0, max(0.0, (clock - BLOOMS) / 40)))
    face = "Fen yawn" if YAWNS <= clock < YAWNS + 30 else "Fen sleepy" if clock >= YAWNS + 30 else "Fen glad"
    blit(face, 62, FEN_SILL + 2, False, 2)
    sill(FEN_WINDOW[0], FEN_SILL, FEN_SIZE[0])
    if BLOOMS + 20 <= clock < YAWNS:
        notes(80, 118, clock - BLOOMS - 20, 20)


def torch(clock: int) -> None:
    flashing = any(start <= clock < start + FLASH_FRAMES for start in FLASHES)
    hillside(clock, 0.7)
    lamp_glow(HILL_X, HILL_TOP + 10, 0.8 if ANSWER <= clock < ANSWER + 16 else 0.0, clock)
    leaning("Fen glad", 62, FEN_SILL, 0)
    pyxel.rect(TORCH_X - 15, TORCH_Y - 4, 16, 8, INK)
    pyxel.rect(TORCH_X - 14, TORCH_Y - 3, 14, 6, MIST)
    pyxel.line(TORCH_X - 13, TORCH_Y - 2, TORCH_X - 2, TORCH_Y - 2, BONE)
    pyxel.rect(TORCH_X, TORCH_Y - 5, 4, 10, GOLD if flashing else STONE)
    sill(FEN_WINDOW[0], FEN_SILL, FEN_SIZE[0])
    if flashing:
        pyxel.dither(0.4)
        pyxel.tri(TORCH_X + 4, TORCH_Y, HILL_X - 6, HILL_TOP, HILL_X + 6, HILL_TOP + 22, GOLD)
        pyxel.dither(1.0)
        pyxel.line(TORCH_X + 4, TORCH_Y, HILL_X, HILL_TOP + 10, BONE)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    if clock < POCKET:
        x = -18 + 136 * clock // DOOR_OPENS
        wisp(x, QUAY_Y - 18 + round(pyxel.sin(clock * 8) * 3), clock, PROP)
