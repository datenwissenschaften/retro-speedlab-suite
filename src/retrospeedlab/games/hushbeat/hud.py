import pyxel

from retrospeedlab.games.hushbeat import layout as at
from retrospeedlab.games.hushbeat.clock import bpm
from retrospeedlab.games.hushbeat.codes import CAGE_BANNER, OPEN_BANNER, ROOM_BANNER, TEMPO_BANNER
from retrospeedlab.games.hushbeat.draw import faded, solid, sprite
from retrospeedlab.games.hushbeat.endless_flow import STRIKE_LIMIT
from retrospeedlab.games.hushbeat.palette import BONE, CYAN, FOG, GOLD, INK, LIME, NIGHT, ORANGE, PINK, RED, SLATE
from retrospeedlab.games.hushbeat.sheet import FONT
from retrospeedlab.games.hushbeat.stage import current_room, heist_rooms, in_boss_room, in_endless, stage_heist
from retrospeedlab.games.hushbeat.themes import THEMES
from retrospeedlab.games.hushbeat.tuning import BANNER_FRAMES, COLUMNS, PLAYFIELD_TOP, ROWS, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_shadowed
from retrospeedlab.games.shared.ram import Memory, triple, word

ROW_ONE, ROW_TWO = 3, 13
LEFT_EDGE, RIGHT_EDGE = 6, 250
BANNER_HEIGHT = 28
SLIDE = 10
SLIDE_STEP = 26
MAESTRO_ROWS = 2
NAME_LEFT = LEFT_EDGE + 26
NAME_GAP = 12
LESSON_Y = PLAYFIELD_TOP + 8
LESSONS = ("ARROWS STEP ON THE BEAT. HOLD X TO DASH.", "LOOT SPEEDS THE SONG. GUARDS KEEP UP.")


def right_text(y: int, label: str, value: str, color: int) -> None:
    width = text_width(label, 1) + 4 + text_width(value, 1)
    write(FONT, RIGHT_EDGE - width, y, label, SLATE, 1)
    write(FONT, RIGHT_EDGE - text_width(value, 1), y, value, color, 1)


def tempo_text(ram: Memory) -> tuple[str, int]:
    if ram[at.PENDING_TEMPO] > ram[at.TEMPO]:
        return f"NEXT {bpm(ram[at.PENDING_TEMPO])} BPM", ORANGE
    return f"{bpm(ram[at.TEMPO])} BPM", BONE


def room_tag(ram: Memory) -> str:
    return f"{ram[at.HEIST] + 1}-{ram[at.ROOM] + 1}"


def draw_heading(ram: Memory, accent: int) -> None:
    if in_endless(ram):
        label = f"ENDLESS {word(ram, at.CLEARED)}"
        write(FONT, LEFT_EDGE, ROW_ONE, label, PINK, 1)
        rooms = f"ROOM {ram[at.ROOM] + 1}/{len(heist_rooms(ram))}"
        write(FONT, LEFT_EDGE + text_width(label, 1) + NAME_GAP, ROW_ONE, rooms, accent, 1)
        return
    write(FONT, LEFT_EDGE, ROW_ONE, room_tag(ram), GOLD, 1)
    write(FONT, NAME_LEFT, ROW_ONE, current_room(ram).name, accent, 1)


def busts_text(ram: Memory) -> tuple[str, int]:
    if in_endless(ram):
        return f"{ram[at.STRIKES]}/{STRIKE_LIMIT}", RED
    return f"{word(ram, at.BUSTS)}", FOG


def draw_hud(ram: Memory) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, INK)
    theme = THEMES[stage_heist(ram)]
    pyxel.line(0, PLAYFIELD_TOP - 1, SCREEN_WIDTH, PLAYFIELD_TOP - 1, theme.accent)
    draw_heading(ram, theme.accent)
    right_text(ROW_ONE, "TIME", stopwatch(triple(ram, at.TIMER)), BONE)
    taken = word(ram, at.ROOM_LOOT).bit_count()
    sprite("Bag icon", LEFT_EDGE, ROW_TWO, False)
    write(FONT, LEFT_EDGE + 11, ROW_TWO, f"{taken}/{len(current_room(ram).loot)}", GOLD, 1)
    sprite("Cuffs icon", LEFT_EDGE + 46, ROW_TWO, False)
    text, color = busts_text(ram)
    write(FONT, LEFT_EDGE + 57, ROW_TWO, text, color, 1)
    sprite("Note icon", LEFT_EDGE + 84, ROW_TWO, False)
    text, color = tempo_text(ram)
    write(FONT, LEFT_EDGE + 95, ROW_TWO, text, color, 1)
    right_text(ROW_TWO, "HAUL", f"{word(ram, at.LOOT_TOTAL) + taken}", GOLD)


def banner_offset(left: int) -> int:
    shown = BANNER_FRAMES - left
    if shown < SLIDE:
        return (SLIDE - shown) * SLIDE_STEP
    if left < SLIDE:
        return -(SLIDE - left) * SLIDE_STEP
    return 0


def banner_tag(ram: Memory) -> str:
    if in_endless(ram):
        return f"ENDLESS LEVEL {word(ram, at.CLEARED) + 1} ROOM {ram[at.ROOM] + 1}"
    return room_tag(ram)


def banner_text(ram: Memory) -> tuple[str, str, int]:
    kind = ram[at.BANNER_KIND]
    if kind == ROOM_BANNER:
        return banner_tag(ram), current_room(ram).name, THEMES[stage_heist(ram)].accent
    if kind == TEMPO_BANNER:
        return "TEMPO UP", f"{bpm(ram[at.TEMPO])} BPM", ORANGE
    if kind == OPEN_BANNER:
        return "PRIZE TAKEN", "EXIT OPEN!", LIME
    if kind == CAGE_BANNER:
        return "ALL NOTES STOLEN", "THE CROWN IS FREE!", PINK
    return "", "", CYAN


def draw_banner(ram: Memory) -> None:
    left = ram[at.BANNER]
    if not left:
        return
    offset = banner_offset(left)
    low = ram[at.HERO_CELL] // COLUMNS >= ROWS // 2
    high_top = MAESTRO_ROWS * TILE if in_boss_room(ram) else 2
    top = PLAYFIELD_TOP + (high_top if low else ROWS * TILE - BANNER_HEIGHT - 2)
    small, big, color = banner_text(ram)
    faded(0.75)
    pyxel.rect(offset, top, SCREEN_WIDTH, BANNER_HEIGHT, INK)
    solid()
    pyxel.line(offset, top, offset + SCREEN_WIDTH, top, color)
    pyxel.line(offset, top + BANNER_HEIGHT - 1, offset + SCREEN_WIDTH, top + BANNER_HEIGHT - 1, color)
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(small, 1)) // 2, top + 4, small, (GOLD, NIGHT), 1)
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(big, 2)) // 2, top + 12, big, (BONE, PINK), 2)


def draw_lesson(ram: Memory) -> None:
    loot = word(ram, at.LOOT_TOTAL)
    if in_endless(ram) or ram[at.HEIST] or loot >= len(LESSONS):
        return
    draw_card(FONT, LESSON_Y, LESSONS[loot], (BONE, INK))
