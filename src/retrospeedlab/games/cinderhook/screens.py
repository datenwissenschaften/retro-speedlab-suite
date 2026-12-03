import pyxel

from retrospeedlab.games.cinderhook import layout as at
from retrospeedlab.games.cinderhook.backdrop import draw_backdrop, draw_sky, draw_town
from retrospeedlab.games.cinderhook.courses import current_course
from retrospeedlab.games.cinderhook.draw import glow, recolor, sprite, tile
from retrospeedlab.games.cinderhook.palette import (
    BARK,
    BONE,
    CLEAR_KEY,
    CYAN,
    DUSK,
    FOG,
    GOLD,
    INK,
    NIGHT,
    ORANGE,
    PINK,
    RED,
    SLATE,
    WOOD,
)
from retrospeedlab.games.cinderhook.props import flame
from retrospeedlab.games.cinderhook.sheet import FONT, spot
from retrospeedlab.games.cinderhook.stages import STAGES
from retrospeedlab.games.cinderhook.themes import THEMES, Theme
from retrospeedlab.games.cinderhook.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import (
    ADVANCE,
    GLYPH_HEIGHT,
    GLYPH_WIDTH,
    cell,
    glyph_index,
    text_width,
    write,
    write_centered,
)
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

LOGO = "CINDERHOOK"
LOGO_SCALE = 3
BLINK_EVERY = 32
NUMBER = 7
HOOK = "THE ROPE IS A FUSE. NEVER LINGER."
TITLE_INK = TitleInk(BONE, NIGHT, GOLD)
MARQUEE_HEIGHT = 84
ROOF_Y = 196
PIVOT = (128, 98)
SWING_LENGTH = 60
HERO_SCALE = 2
SWING_REACH = 50
SPLIT_TOP = 118
SPLIT_GAP = 11
FIREWORK_COLORS = (PINK, GOLD, CYAN, ORANGE, BONE)


def logo_glyph(character: str, x: int, y: int, color: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    pyxel.pal(1, color)
    offset = (LOGO_SCALE - 1) * GLYPH_WIDTH // 2, (LOGO_SCALE - 1) * GLYPH_HEIGHT // 2
    pyxel.blt(x + offset[0], y + offset[1], FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, 0, 0, LOGO_SCALE)
    pyxel.pal()


def draw_logo(frame: int) -> None:
    advance = ADVANCE * LOGO_SCALE
    left = (SCREEN_WIDTH - len(LOGO) * advance + LOGO_SCALE) // 2
    for index, character in enumerate(LOGO):
        x = left + index * advance
        hot = (frame // 4 + index * 3) % 30 < 3
        logo_glyph(character, x + 2, LOGO_Y + 3, NIGHT)
        logo_glyph(character, x, LOGO_Y, BONE if hot else (ORANGE if index < len("CINDER") else GOLD))
    for index in range(0, SCREEN_WIDTH, 4):
        pyxel.pset(left + (index * 7 + frame) % (SCREEN_WIDTH - 2 * left), LOGO_Y - 4 - index % 3, RED)


def roof_strip(theme: Theme, y: int) -> None:
    recolor(theme.roof)
    for x in range(0, SCREEN_WIDTH, TILE):
        tile("Roof cap", x, y)
        for row in range(1, 6):
            tile("Wall A" if (x // TILE + row) % 2 else "Wall B", x, y + row * TILE)
    pyxel.pal()


def title_swing(frame: int) -> None:
    angle = pyxel.sin(frame * 3) * SWING_REACH
    x = PIVOT[0] + int(pyxel.sin(angle) * SWING_LENGTH)
    y = PIVOT[1] + int(pyxel.cos(angle) * SWING_LENGTH)
    pyxel.line(PIVOT[0], MARQUEE_HEIGHT, PIVOT[0], PIVOT[1] - 4, SLATE)
    pyxel.line(PIVOT[0], PIVOT[1], x, y - 5, WOOD)
    pyxel.circ(x, y - 5, 1 + frame // 2 % 2, GOLD)
    sprite("Ring", PIVOT[0] - 4, PIVOT[1] - 4, False)
    flame(x, y - 16, 4, frame)
    big_flick(x, y - 4, pyxel.cos(frame * 3) < 0)


def big_flick(x: int, y: int, mirrored: bool) -> None:
    placement = spot("Flick swing")
    width = -placement.width if mirrored else placement.width
    left, top = x - placement.width // 2, y - placement.height // 2
    pyxel.blt(left, top, placement.bank, placement.x, placement.y, width, placement.height, CLEAR_KEY, 0, HERO_SCALE)


def draw_title(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    draw_sky(THEMES[0], frame)
    draw_town(THEMES[0], frame, frame)
    pyxel.rect(0, 0, SCREEN_WIDTH, MARQUEE_HEIGHT, NIGHT)
    pyxel.line(0, MARQUEE_HEIGHT, SCREEN_WIDTH, MARQUEE_HEIGHT, RED)
    roof_strip(THEMES[0], ROOF_Y)
    draw_logo(frame)
    title_swing(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), frame, TITLE_INK)


def intro_lines(ram: bytes) -> tuple[str, str]:
    if ram[at.ENDLESS]:
        return "ENDLESS RUN", f"CLEARED {word(ram, at.ENDLESS_CLEARED)}   LIVES {ram[at.LIVES]}"
    heading = f"{ram[at.STAGE] + 1} OF {len(STAGES)}"
    return heading, f"TIME {stopwatch(triple(ram, at.TIMER))}   DEATHS {word(ram, at.DEATHS)}"


def draw_intro(ram: bytes) -> None:
    course, theme = current_course(ram), THEMES[ram[at.STAGE]]
    heading, status = intro_lines(ram)
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    draw_backdrop(theme, frame * 2, frame)
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, INK)
    roof_strip(theme, ROOF_Y)
    pyxel.dither(0.7)
    pyxel.rect(0, 46, SCREEN_WIDTH, 84, INK)
    pyxel.dither(1.0)
    write_centered(FONT, 54, heading, (GOLD, NIGHT), 1)
    write_centered(FONT, 72, course.name, (theme.edge, NIGHT), 2)
    write_centered(FONT, 98, course.hint, (BONE, INK), 1)
    write_centered(FONT, 114, status, (FOG, INK), 1)
    flame(64, ROOF_Y - 17, 3, frame)
    sprite("Flick stand", 59, ROOF_Y - 16, False)


def clear_tally(ram: bytes) -> str:
    if ram[at.ENDLESS]:
        return f"LEVELS CLEARED {word(ram, at.ENDLESS_CLEARED) + 1}   BEST CHAIN x{ram[at.BEST_CHAIN]}"
    return f"DEATHS HERE {ram[at.STAGE_DEATHS + ram[at.STAGE]]}   BEST CHAIN x{ram[at.BEST_CHAIN]}"


def draw_clear(ram: bytes) -> None:
    top = PLAYFIELD_TOP + 60
    pyxel.dither(0.7)
    pyxel.rect(0, top - 12, SCREEN_WIDTH, 72, INK)
    pyxel.dither(1.0)
    write_centered(FONT, top, f"{current_course(ram).name} LIT!", (GOLD, RED), 2)
    write_centered(FONT, top + 26, f"SPLIT {stopwatch(triple(ram, at.SPLIT))}", (BONE, INK), 1)
    write_centered(FONT, top + 40, clear_tally(ram), (FOG, INK), 1)


def split_line(ram: bytes, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    frames = triple(ram, at.STAGE_SPLITS + index * at.SPLIT_SIZE)
    write(FONT, 28, y, f"{index + 1} {STAGES[index].name}", THEMES[index].edge, 1)
    write(FONT, 166, y, f"x{ram[at.STAGE_DEATHS + index]}", RED, 1)
    text = stopwatch(frames)
    write(FONT, 228 - text_width(text, 1), y, text, BONE, 1)


def fireworks(frame: int) -> None:
    for index in range(5):
        moment = (frame + index * 31) % 90
        if moment >= 60:
            continue
        x, y = 30 + index * 49, 26 + (index * 23) % 44
        color = FIREWORK_COLORS[(frame // 90 + index) % len(FIREWORK_COLORS)]
        for ring, step in ((moment // 2, 24), (moment // 3, 45)):
            for spoke in range(0, 360, step):
                pyxel.pset(x + int(pyxel.cos(spoke) * ring), y + int(pyxel.sin(spoke) * ring) + moment // 8, color)


def draw_win(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(NIGHT)
    fireworks(frame)
    write_centered(FONT, 16, "THE FESTIVAL BURNS BRIGHT", (GOLD, RED), 1)
    write_centered(FONT, 34, stopwatch(triple(ram, at.TIMER)), (BONE, DUSK), 2)
    hooks, deaths = word(ram, at.HOOKS), word(ram, at.DEATHS)
    write_centered(FONT, 70, f"DEATHS {deaths}   HOOKS {hooks}   BEST CHAIN x{ram[at.BEST_CHAIN]}", (FOG, INK), 1)
    write_centered(FONT, 100, "COURSE                DEATHS   SPLIT", (SLATE, INK), 1)
    for index in range(len(STAGES)):
        split_line(ram, index)
    glow(128, 206, 14, ORANGE, 0.3)
    flame(128, 199, 4, frame)
    sprite("Flick stand", 123, 200, frame // 60 % 2 == 1)
    pyxel.line(0, 216, SCREEN_WIDTH, 216, BARK)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 226, "ENTER FOR THE TITLE", (BONE, RED), 1)
