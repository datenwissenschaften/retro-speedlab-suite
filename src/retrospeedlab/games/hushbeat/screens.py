import pyxel

from retrospeedlab.games.hushbeat import layout as at
from retrospeedlab.games.hushbeat.clock import bpm
from retrospeedlab.games.hushbeat.draw import faded, scaled_sprite, solid, sprite
from retrospeedlab.games.hushbeat.heists import HEISTS
from retrospeedlab.games.hushbeat.palette import BONE, DUSK, FOG, GOLD, INK, NIGHT, ORANGE, PINK, PLUM, RED, SLATE
from retrospeedlab.games.hushbeat.sheet import FONT
from retrospeedlab.games.hushbeat.themes import THEMES
from retrospeedlab.games.hushbeat.tuning import BEATS_PER_BAR, SCREEN_HEIGHT, SCREEN_WIDTH, TILE
from retrospeedlab.games.hushbeat.world_map import ROOMS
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
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

LOGO = "HUSHBEAT"
LOGO_SCALE = 4
NUMBER = 9
HOOK = "STEAL TO THE BEAT. IT ONLY GETS FASTER."
TITLE_INK = TitleInk(BONE, INK, GOLD)
HERO_SCALE = 2
ROOF_Y = 184
STAR_COUNT = 40
STAR_SEED = 37
BUILDINGS = ((0, 40, 150), (40, 32, 130), (72, 48, 160), (120, 28, 140), (148, 44, 120), (192, 36, 150), (228, 28, 135))
WINDOW_STEP = 8
SPLIT_TOP = 118
SPLIT_GAP = 11
PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT = 8, 4, 240, 214


def logo_glyph(character: str, x: int, y: int, color: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    pyxel.pal(1, color)
    offset = (LOGO_SCALE - 1) * GLYPH_WIDTH // 2, (LOGO_SCALE - 1) * GLYPH_HEIGHT // 2
    pyxel.blt(x + offset[0], y + offset[1], FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, 0, 0, LOGO_SCALE)
    pyxel.pal()


def draw_logo(ram: Memory) -> None:
    advance = ADVANCE * LOGO_SCALE
    left = (SCREEN_WIDTH - len(LOGO) * advance + LOGO_SCALE) // 2
    beat = ram[at.BAR_BEAT]
    lift = 4 if ram[at.BEAT_PHASE] < 6 else 0
    for index, character in enumerate(LOGO):
        x = left + index * advance
        hop = lift if index % BEATS_PER_BAR == beat else 0
        logo_glyph(character, x + 3, LOGO_Y + 4 - hop, NIGHT)
        logo_glyph(character, x, LOGO_Y - hop, GOLD if index < len("HUSH") else PINK)


def draw_sky(frame: int) -> None:
    pyxel.cls(INK)
    for star in range(STAR_COUNT):
        x, y = star * STAR_SEED * 7 % SCREEN_WIDTH, star * STAR_SEED % 120
        pyxel.pset(x, y, BONE if (star + frame // 16) % 5 else FOG)
    pyxel.circ(222, 100, 14, BONE)
    pyxel.circ(217, 97, 3, FOG)
    pyxel.circ(227, 105, 2, FOG)


def draw_city(ram: Memory) -> None:
    lit_beat = ram[at.BAR_BEAT]
    for band in range(4):
        pyxel.rect(0, 100 + band * 20, SCREEN_WIDTH, 20, NIGHT if band % 2 else INK)
    for left, width, top in BUILDINGS:
        pyxel.rect(left, top, width, ROOF_Y - top, DUSK)
        for wx in range(left + 4, left + width - 4, WINDOW_STEP):
            for wy in range(top + 6, ROOF_Y - 6, WINDOW_STEP + 2):
                lit = (wx // WINDOW_STEP + wy // WINDOW_STEP + lit_beat) % 3 == 0
                pyxel.rect(wx, wy, 3, 4, GOLD if lit else NIGHT)
    pyxel.rect(0, ROOF_Y, SCREEN_WIDTH, SCREEN_HEIGHT - ROOF_Y, NIGHT)
    pyxel.line(0, ROOF_Y, SCREEN_WIDTH, ROOF_Y, SLATE)


def draw_sneak(ram: Memory) -> None:
    beats = ram[at.SONG_BAR] * BEATS_PER_BAR + ram[at.BAR_BEAT]
    progress = min(1.0, ram[at.BEAT_PHASE] / 6)
    x = (beats * TILE + round(progress * TILE)) % (SCREEN_WIDTH + 64) - 32
    scaled_sprite("Juno side step" if progress < 1.0 else "Juno side", (x, ROOF_Y - TILE), HERO_SCALE)
    guard_x = x - 96
    faded(0.4)
    pyxel.rect(guard_x + 18, ROOF_Y - 20, 56, 14, GOLD)
    solid()
    scaled_sprite("Guard side", (guard_x, ROOF_Y - TILE), HERO_SCALE)


def draw_title(ram: Memory) -> None:
    frame = ram[at.FRAME]
    draw_sky(frame)
    draw_city(ram)
    draw_logo(ram)
    draw_sneak(ram)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), frame, TITLE_INK)


def themed_band(heist: int, y: int) -> None:
    theme = THEMES[heist]
    pyxel.rect(0, y, SCREEN_WIDTH, TILE, theme.wall_face[0])
    for stripe in range(1, SCREEN_WIDTH, 4):
        pyxel.line(stripe, y + 2, stripe, y + TILE - 3, theme.wall_face[1])
    pyxel.line(0, y, SCREEN_WIDTH, y, theme.trim)
    pyxel.line(0, y + TILE - 1, SCREEN_WIDTH, y + TILE - 1, theme.trim)


def draw_intro(ram: Memory) -> None:
    heist = ram[at.HEIST]
    plan = HEISTS[heist]
    theme = THEMES[heist]
    pyxel.cls(INK)
    themed_band(heist, 20)
    themed_band(heist, 204)
    write_centered(FONT, 46, f"HEIST {heist + 1} OF {len(HEISTS)}", (GOLD, NIGHT), 1)
    write_centered(FONT, 60, plan.name, (theme.accent, NIGHT), 2)
    glow = 22 + ram[at.FRAME] // 8 % 3
    faded(0.35)
    pyxel.circ(128, 112, glow, GOLD)
    solid()
    scaled_sprite(plan.prize, (128, 112), 3)
    write_centered(FONT, 144, f"TARGET: THE {plan.prize.upper()}", (BONE, INK), 1)
    write_centered(FONT, 158, plan.hint, (FOG, INK), 1)
    write_centered(FONT, 176, f"THE SONG STARTS AT {bpm(plan.base_tempo)} BPM", (ORANGE, INK), 1)
    write_centered(FONT, 188, f"TIME {stopwatch(triple(ram, at.TIMER))}", (SLATE, INK), 1)


def split_line(ram: Memory, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    total = sum(len(room.loot) for room in ROOMS[index])
    write(FONT, 22, y, f"{index + 1} {HEISTS[index].name}", THEMES[index].accent, 1)
    write(FONT, 148, y, f"{ram[at.HEIST_LOOT + index]}/{total}", GOLD, 1)
    write(FONT, 180, y, f"x{ram[at.HEIST_BUSTS + index]}", RED, 1)
    text = stopwatch(triple(ram, at.HEIST_SPLITS + index * at.SPLIT_SIZE))
    write(FONT, 236 - text_width(text, 1), y, text, BONE, 1)


def draw_win(ram: Memory) -> None:
    draw_sky(ram[at.FRAME])
    pyxel.rect(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, INK)
    pyxel.rectb(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, PLUM)
    write_centered(FONT, 12, "CROWN TAKEN", (GOLD, NIGHT), 2)
    write_centered(FONT, 30, "THE MAESTRO MISSED A BEAT.", (PINK, INK), 1)
    write_centered(FONT, 44, stopwatch(triple(ram, at.TIMER)), (BONE, PINK), 2)
    haul = word(ram, at.LOOT_TOTAL)
    every = sum(len(room.loot) for rooms in ROOMS for room in rooms)
    write_centered(FONT, 66, f"HAUL {haul}/{every}   BUSTS {word(ram, at.BUSTS)}", (BONE, INK), 1)
    streak, close = word(ram, at.BEST_STREAK), word(ram, at.CLOSE_CALLS)
    write_centered(FONT, 78, f"BEST STREAK {streak}   CLOSE CALLS {close}", (FOG, INK), 1)
    write(FONT, 22, 102, "HEIST", SLATE, 1)
    write(FONT, 148, 102, "LOOT BUSTS", SLATE, 1)
    write(FONT, 212, 102, "SPLIT", SLATE, 1)
    for index in range(len(HEISTS)):
        split_line(ram, index)
    sprite("Juno down", 120, 198, False)
    sprite("Crown", 120, 186 - (2 if ram[at.FRAME] // 15 % 2 else 0), False)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // 30 % 2 == 0:
        write_centered(FONT, 222, "PRESS ENTER", (RED, INK), 1)
