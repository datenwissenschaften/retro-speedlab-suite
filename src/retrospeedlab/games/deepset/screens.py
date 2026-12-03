import pyxel

from retrospeedlab.games.deepset import layout as at
from retrospeedlab.games.deepset.codes import FLIT, GRUB, PUFF, SLAG, SNAPPER, SPITTER
from retrospeedlab.games.deepset.depths import current_depth
from retrospeedlab.games.deepset.draw import glow, recolor, sprite, tile
from retrospeedlab.games.deepset.endless import cleared, in_endless
from retrospeedlab.games.deepset.palette import BONE, CLEAR_KEY, GOLD, INK, NIGHT, ORANGE, RED, SKY, STONE
from retrospeedlab.games.deepset.plans import BOSS_DEPTH, PLANS
from retrospeedlab.games.deepset.sheet import FONT, spot
from retrospeedlab.games.deepset.themes import THEMES, Theme
from retrospeedlab.games.deepset.tuning import SCREEN_WIDTH, TILE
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

LOGO = "DEEPSET"
LOGO_SCALE = 4
LOGO_STAGGER = 2
BLINK_EVERY = 32
NUMBER = 8
HOOK = "WET MORTAR DOWN. DRY GROUND UP."
TITLE_INK = TitleInk(BONE, INK, GOLD)
HERO_SCALE = 2
WALL_COLUMNS = 2
TITLE_CYCLE = 150
SPIKE_ROW_Y = 166
SPIKE_LEFT, SPIKE_RIGHT = 64, 192
PAVE_LEFT = 112
PAVE_TILES = 4
FIRE_AT, SET_AT, LAND_AT = 30, 52, 86
HOVER_Y = 100
SPLIT_TOP = 124
PARADE_Y = 152
PARADE_STEP = 20
STRIP_Y = 172
STRIP_TILES = 12
STRIP_MORTAR = frozenset({5, 6, 7})
FOE_NAMES = {PUFF: "Puff", GRUB: "Grub", SNAPPER: "Snapper", FLIT: "Flit", SPITTER: "Spitter"}
SPITTER_DEPTHS = tuple(any(name.startswith("gallery") for name in plan.chambers) for plan in PLANS)
SPLIT_GAP = 11
ENDLESS_HINT = "THE BORE NEVER ENDS."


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
        lower = index >= len("DEEP")
        y = LOGO_Y + index * LOGO_STAGGER + (1 if (frame // 4 + index * 3) % 30 == 0 else 0)
        logo_glyph(character, x + 3, y + 3, NIGHT)
        logo_glyph(character, x, y, GOLD if lower else SKY)


def shaft_walls(theme: Theme, top: int, bottom: int) -> None:
    recolor(theme.rock)
    for y in range(top, bottom, TILE):
        for column in range(WALL_COLUMNS):
            name = "Rock A" if (column + y // TILE) % 2 else "Rock B"
            tile(name, column * TILE, y)
            tile(name, SCREEN_WIDTH - (column + 1) * TILE, y)
    pyxel.pal()
    pyxel.line(WALL_COLUMNS * TILE, top, WALL_COLUMNS * TILE, bottom, theme.edge)
    pyxel.line(SCREEN_WIDTH - WALL_COLUMNS * TILE - 1, top, SCREEN_WIDTH - WALL_COLUMNS * TILE - 1, bottom, theme.edge)


def title_scene(frame: int) -> None:
    phase = frame % TITLE_CYCLE
    paved = phase >= SET_AT
    for x in range(SPIKE_LEFT, SPIKE_RIGHT, TILE):
        mortar = paved and PAVE_LEFT <= x < PAVE_LEFT + PAVE_TILES * TILE
        tile("Mortar" if mortar else "Spikes", x, SPIKE_ROW_Y)
        recolor(THEMES[0].rock)
        tile("Rock A", x, SPIKE_ROW_Y + TILE)
        pyxel.pal()
    if FIRE_AT <= phase < SET_AT:
        glob_y = HOVER_Y + 12 + (phase - FIRE_AT) * 3
        sprite("Glob", PAVE_LEFT + 14, glob_y, False)
    if phase == SET_AT or phase == SET_AT + 1:
        glow(PAVE_LEFT + 16, SPIKE_ROW_Y, 16, GOLD, 0.6)
    land = max(0, min(SPIKE_ROW_Y - 12 - HOVER_Y, (phase - LAND_AT) * 4)) if phase >= LAND_AT else 0
    bob = 0 if phase >= LAND_AT else (phase // 6) % 2
    look = (
        "Tam stand" if land == SPIKE_ROW_Y - 12 - HOVER_Y else "Tam fire" if FIRE_AT <= phase < SET_AT else "Tam fall"
    )
    big_tam(look, PAVE_LEFT + 16, HOVER_Y + land + bob)
    if paved:
        write(FONT, PAVE_LEFT + 30, SPIKE_ROW_Y - 14, "SET!", GOLD, 1)


def big_tam(name: str, center_x: int, top: int) -> None:
    placement = spot(name)
    x, y = center_x - placement.width // 2, top - placement.height // 2
    pyxel.blt(
        x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY, 0, HERO_SCALE
    )


def draw_title(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    shaft_walls(THEMES[0], 0, 240)
    draw_logo(frame)
    title_scene(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), frame, TITLE_INK)


def parade_kinds(ram: bytes) -> list[int]:
    if in_endless(ram):
        return sorted({foe.kind for foe in current_depth(ram).foes})
    plan = PLANS[ram[at.DEPTH]]
    return sorted({*plan.air, *plan.ground, *((SPITTER,) if SPITTER_DEPTHS[ram[at.DEPTH]] else ())})


def foe_parade(kinds: list[int], frame: int) -> None:
    left = (SCREEN_WIDTH - len(kinds) * PARADE_STEP) // 2
    for index, kind in enumerate(kinds):
        flap = frame // 12 % 2 + 1
        sprite(f"{FOE_NAMES[kind]} {flap}", left + index * PARADE_STEP + 4, PARADE_Y, False)


def hazard_strip(depth: int) -> None:
    theme = THEMES[depth]
    left = (SCREEN_WIDTH - STRIP_TILES * TILE) // 2
    name = "Slag 1" if PLANS[depth].hazard == SLAG else "Spikes"
    for index in range(STRIP_TILES):
        x = left + index * TILE
        if index in STRIP_MORTAR:
            tile("Mortar", x, STRIP_Y)
            continue
        recolor(theme.hazard)
        tile(name, x, STRIP_Y)
        pyxel.pal()


def intro_lines(ram: bytes) -> tuple[str, str, str]:
    depth = ram[at.DEPTH]
    if in_endless(ram):
        return f"ENDLESS LEVEL {cleared(ram) + 1}", ENDLESS_HINT, f"LIVES LEFT {ram[at.ENDLESS_LIVES]}"
    label = "THE NEST" if depth == BOSS_DEPTH else f"DEPTH {depth + 1} OF {BOSS_DEPTH}"
    return label, *PLANS[depth].hint


def draw_intro(ram: bytes) -> None:
    depth = ram[at.DEPTH]
    theme = THEMES[depth]
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    shaft_walls(theme, 0, 240)
    label, first_hint, second_hint = intro_lines(ram)
    write_centered(FONT, 46, label, (GOLD, NIGHT), 1)
    write_centered(FONT, 66, PLANS[depth].name, (theme.edge, NIGHT), 2)
    write_centered(FONT, 100, first_hint, (BONE, INK), 1)
    write_centered(FONT, 112, second_hint, (BONE, INK), 1)
    sprite("Tam fall", SCREEN_WIDTH // 2 - 4, 132 + frame // 8 % 2, frame // 30 % 2 == 0)
    glow(SCREEN_WIDTH // 2, 138, 12, theme.glow, 0.2)
    if depth != BOSS_DEPTH:
        foe_parade(parade_kinds(ram), frame)
        hazard_strip(depth)
    write_centered(FONT, 196, f"TIME {stopwatch(triple(ram, at.TIMER))}", (STONE, INK), 1)
    write_centered(FONT, 208, f"DEATHS {word(ram, at.DEATHS)}", (STONE, INK), 1)


def draw_clear(ram: bytes) -> None:
    depth = ram[at.DEPTH]
    top = 84
    pyxel.dither(0.75)
    pyxel.rect(0, top - 12, SCREEN_WIDTH, 70, INK)
    pyxel.dither(1.0)
    pyxel.line(0, top - 12, SCREEN_WIDTH, top - 12, THEMES[depth].glow)
    pyxel.line(0, top + 57, SCREEN_WIDTH, top + 57, THEMES[depth].glow)
    label = f"LEVEL {cleared(ram) + 1} CLEARED" if in_endless(ram) else "CLEARED"
    write_centered(FONT, top - 4, label, (THEMES[depth].edge, NIGHT), 1)
    write_centered(FONT, top + 8, PLANS[depth].name, (GOLD, NIGHT), 2)
    write_centered(FONT, top + 28, f"SPLIT {stopwatch(triple(ram, at.SPLIT))}", (BONE, INK), 1)
    write_centered(FONT, top + 40, f"DEATHS HERE {ram[at.DEPTH_DEATHS + depth]}", (RED, INK), 1)


def split_line(ram: bytes, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    frames = triple(ram, at.DEPTH_SPLITS + index * at.SPLIT_SIZE)
    write(FONT, 30, y, f"{index + 1} {PLANS[index].name}", THEMES[index].edge, 1)
    text = stopwatch(frames)
    write(FONT, 226 - text_width(text, 1), y, text, BONE, 1)
    write(FONT, 162, y, f"x{ram[at.DEPTH_DEATHS + index]}", RED, 1)


def draw_win(ram: bytes) -> None:
    pyxel.cls(INK)
    frame = ram[at.FRAME]
    write_centered(FONT, 14, "THE TOWN STANDS", (GOLD, NIGHT), 2)
    write_centered(FONT, 38, stopwatch(triple(ram, at.TIMER)), (SKY, NIGHT), 2)
    stats = f"DEATHS {word(ram, at.DEATHS)}  SHOTS {word(ram, at.SHOTS)}  SET {word(ram, at.PAVES)}"
    write_centered(FONT, 66, stats, (BONE, INK), 1)
    write_centered(FONT, 78, f"FOES {word(ram, at.KILLS)}  BEST COMBO {ram[at.BEST_COMBO]}", (BONE, INK), 1)
    write_centered(FONT, 104, "DEPTH                 DEATHS   SPLIT", (STONE, INK), 1)
    for index in range(len(PLANS)):
        split_line(ram, index)
    sprite("Tam stand", SCREEN_WIDTH // 2 - 4, 206, frame // 40 % 2 == 1)
    tile("Mortar", SCREEN_WIDTH // 2 - 8, 218)
    tile("Mortar", SCREEN_WIDTH // 2, 218)
    glow(SCREEN_WIDTH // 2, 212, 12, ORANGE, 0.2)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 230, "PRESS START", (RED, INK), 1)
