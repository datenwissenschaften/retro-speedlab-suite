import pyxel

from retrospeedlab.games.blinkwisp import layout as at
from retrospeedlab.games.blinkwisp.actors import FIRE
from retrospeedlab.games.blinkwisp.areas import AREAS
from retrospeedlab.games.blinkwisp.draw import recolor, sprite
from retrospeedlab.games.blinkwisp.endless_run import cleared, endless
from retrospeedlab.games.blinkwisp.palette import BONE, DEEP, DUSK, GOLD, INK, MIST, ORANGE, ROSE, STONE
from retrospeedlab.games.blinkwisp.sheet import FONT
from retrospeedlab.games.blinkwisp.tuning import MAX_HEALTH, PLAYFIELD_TOP, SCREEN_WIDTH
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.shared.ram import triple

ROW_ONE, ROW_TWO = 5, 19
LEFT_EDGE, RIGHT_EDGE = 6, 250
DIMMED = tuple((color, DEEP) for color in range(16))
CHAIN_X = 102
CHAIN_SHOWN = 2
ENDLESS_LABEL = "ENDLESS"
LESSON_Y = 226
THROW, BLINK, AIM, RECALL = (
    "X: THROW THE WISP",
    "X AGAIN: BLINK TO THE WISP",
    "HOLD Z TO AIM WITHOUT WALKING",
    "Z: CALL THE WISP BACK",
)


def labelled(x: int, y: int, label: str, value: str, color: int) -> int:
    write(FONT, x, y, label, STONE, 1)
    after = x + text_width(label, 1) + 4
    write(FONT, after, y, value, color, 1)
    return after + text_width(value, 1)


def right_labelled(y: int, label: str, value: str) -> None:
    width = text_width(label, 1) + 4 + text_width(value, 1)
    labelled(RIGHT_EDGE - width, y, label, value, BONE)


def wisp_icon(ram: bytes, frame: int) -> None:
    flying = bool(ram[at.WISP_FLYING])
    recolor(FIRE if ram[at.WISP_FIRE] else DIMMED if flying or ram[at.WISP_COOLDOWN] else ())
    sprite(f"Wisp {frame // 5 % 3 + 1}", LEFT_EDGE + 34, ROW_TWO - 1, False)
    pyxel.pal()


def chain_meter(ram: bytes, frame: int) -> None:
    chain = ram[at.CHAIN]
    if chain < CHAIN_SHOWN:
        return
    write(FONT, CHAIN_X, ROW_TWO, "CHAIN", MIST, 1)
    color = GOLD if frame // 4 % 2 else ORANGE if chain >= 10 else BONE
    write(FONT, CHAIN_X + 34, ROW_TWO - 4, f"x{chain}", color, 2)


def campaign_rows(ram: bytes) -> None:
    area = ram[at.AREA]
    write(FONT, LEFT_EDGE, ROW_ONE, f"{area + 1}-{ram[at.ROOM] + 1}", GOLD, 1)
    write(FONT, LEFT_EDGE + 30, ROW_ONE, AREAS[area].name, ROSE, 1)
    right_labelled(ROW_TWO, "SPLIT", stopwatch(triple(ram, at.SPLIT)))


def endless_rows(ram: bytes) -> None:
    write(FONT, LEFT_EDGE, ROW_ONE, ENDLESS_LABEL, GOLD, 1)
    labelled(LEFT_EDGE + text_width(ENDLESS_LABEL, 1) + 8, ROW_ONE, "CLEARED", str(cleared(ram)), ROSE)
    right_labelled(ROW_TWO, "LIVES", str(ram[at.ENDLESS_LIVES]))


def draw_hud(ram: bytes, frame: int) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, INK)
    pyxel.line(0, PLAYFIELD_TOP - 1, SCREEN_WIDTH, PLAYFIELD_TOP - 1, DUSK)
    if endless(ram):
        endless_rows(ram)
    else:
        campaign_rows(ram)
    right_labelled(ROW_ONE, "TIME", stopwatch(triple(ram, at.TIMER)))
    for index in range(MAX_HEALTH):
        sprite("Heart" if index < ram[at.HEALTH] else "Empty heart", LEFT_EDGE + index * 10, ROW_TWO - 1, False)
    wisp_icon(ram, frame)
    labelled(LEFT_EDGE + 46, ROW_TWO, "", f"{triple(ram, at.SCORE):07d}", BONE)
    chain_meter(ram, frame)


def lesson(ram: bytes) -> str:
    flying = bool(ram[at.WISP_FLYING])
    room = ram[at.ROOM]
    if room == 0:
        return BLINK if flying else THROW
    if room == 1:
        return "" if flying else AIM
    return RECALL if room == 2 and flying else ""


def draw_lesson(ram: bytes) -> None:
    if endless(ram) or ram[at.AREA]:
        return
    text = lesson(ram)
    if text:
        draw_card(FONT, LESSON_Y, text, (BONE, INK))
