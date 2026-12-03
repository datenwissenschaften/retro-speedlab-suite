import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn.codes import BROTH
from retrospeedlab.games.embercairn.draw import big_sprite, faded, solid
from retrospeedlab.games.embercairn.palette import BONE, DUSK, EMBER, FLAME, INK, MIST, SLATE
from retrospeedlab.games.embercairn.sheet import FONT, UPGRADE_ICONS
from retrospeedlab.games.embercairn.tuning import PLAYFIELD_TOP, SCREEN_WIDTH
from retrospeedlab.games.embercairn.upgrades import CAPS, level
from retrospeedlab.games.shared.font import text_width, write, write_centered
from retrospeedlab.games.shared.ram import Memory

UPGRADE_TEXT = (
    ("KINDLE", "ONE MORE FLAME CIRCLES THE CAIRN"),
    ("WIDE RING", "THE FLAMES CIRCLE FARTHER OUT"),
    ("UPDRAFT", "THE FLAMES SPIN FASTER"),
    ("LONG STRIDE", "YOU WALK FASTER"),
    ("DEEP POCKETS", "CARRY FIVE MORE EMBERS"),
    ("EMBER LURE", "EMBERS DRIFT TO YOU FROM FARTHER"),
    ("OAK KINDLING", "CAIRNS BURN TEN SECONDS LONGER"),
    ("WARM HEART", "ONE MORE WARMTH, FULLY WARMED"),
    ("WHITE FIRE", "EVERY FLAME BURNS HOTTER"),
    ("MUG OF BROTH", "TWO WARMTH BACK"),
)
PANEL_LEFT, PANEL_WIDTH = 14, 228
CARD_TOP, CARD_HEIGHT, CARD_GAP = PLAYFIELD_TOP + 44, 32, 6
TEXT_LEFT = PANEL_LEFT + 30
PIP_STEP = 5


def draw_pips(ram: Memory, kind: int, x: int, y: int) -> None:
    if kind == BROTH:
        return
    for pip in range(CAPS[kind]):
        pyxel.rect(x + pip * PIP_STEP, y, 3, 3, FLAME if pip < level(ram, kind) else DUSK)


def draw_card(ram: Memory, index: int, chosen: bool) -> None:
    kind = ram[at.OPTIONS + index] % len(UPGRADE_TEXT)
    top = CARD_TOP + index * (CARD_HEIGHT + CARD_GAP)
    pyxel.rect(PANEL_LEFT, top, PANEL_WIDTH, CARD_HEIGHT, DUSK if chosen else INK)
    pyxel.rectb(PANEL_LEFT, top, PANEL_WIDTH, CARD_HEIGHT, FLAME if chosen else SLATE)
    big_sprite(UPGRADE_ICONS[kind], PANEL_LEFT + 6, top + 8, 2)
    name, text = UPGRADE_TEXT[kind]
    write(FONT, TEXT_LEFT, top + 7, name, FLAME if chosen else BONE, 1)
    write(FONT, TEXT_LEFT, top + 19, text, MIST if chosen else SLATE, 1)
    draw_pips(ram, kind, PANEL_LEFT + PANEL_WIDTH - 24, top + 8)
    if chosen and ram[at.FRAME] // 8 % 2:
        pyxel.tri(PANEL_LEFT - 8, top + 12, PANEL_LEFT - 8, top + 18, PANEL_LEFT - 4, top + 15, FLAME)


def draw_pick(ram: Memory) -> None:
    faded(0.7)
    pyxel.rect(0, PLAYFIELD_TOP, SCREEN_WIDTH, 208, INK)
    solid()
    write_centered(FONT, PLAYFIELD_TOP + 12, "THE FIRE GROWS", (FLAME, EMBER), 2)
    left = ram[at.PENDING]
    note = "PICK ONE" if left <= 1 else f"PICK ONE  ({left} TO PICK)"
    write(FONT, (SCREEN_WIDTH - text_width(note, 1)) // 2, PLAYFIELD_TOP + 34, note, MIST, 1)
    for index in range(at.OPTION_COUNT):
        draw_card(ram, index, index == ram[at.CURSOR] % at.OPTION_COUNT)
    write_centered(FONT, PLAYFIELD_TOP + 170, "UP DOWN CHOOSE   X TAKE", (BONE, INK), 1)
