import pyxel

from retrospeedlab.games.hushbeat import layout as at
from retrospeedlab.games.hushbeat.clock import bpm
from retrospeedlab.games.hushbeat.codes import GOOD, PERFECT, PLAY, STUMBLED
from retrospeedlab.games.hushbeat.draw import faded, solid
from retrospeedlab.games.hushbeat.palette import BONE, CYAN, DUSK, FOG, GOLD, INK, LIME, NIGHT, ORANGE, RED, SLATE
from retrospeedlab.games.hushbeat.sheet import FONT
from retrospeedlab.games.hushbeat.stage import stage_heist
from retrospeedlab.games.hushbeat.themes import THEMES
from retrospeedlab.games.hushbeat.tuning import (
    BEAT_LADDER,
    BEATS_PER_BAR,
    DASH_COOLDOWN,
    EARLY_WINDOW,
    SCREEN_WIDTH,
    TRACK_TOP,
)
from retrospeedlab.games.shared.font import text_width, write, write_shadowed
from retrospeedlab.games.shared.ram import Memory, word

CENTER = SCREEN_WIDTH // 2
MIDDLE = TRACK_TOP + 12
PIXELS_PER_FRAME = 1.25
REACH = 70
MARKERS = 6
FLASH_FRAMES = 4
GRADE_Y = TRACK_TOP - 12
GRADES = {PERFECT: ("PERFECT", CYAN), GOOD: ("GOOD", LIME), STUMBLED: ("OFF BEAT", RED)}
PIP_WIDTH = 6


def upcoming(ram: Memory) -> list[tuple[int, bool, bool]]:
    beats: list[tuple[int, bool, bool]] = []
    frames = ram[at.BEAT_LENGTH] - ram[at.BEAT_PHASE]
    bar_beat = ram[at.BAR_BEAT]
    faster = False
    for _ in range(MARKERS):
        bar_beat = (bar_beat + 1) % BEATS_PER_BAR
        down = bar_beat == 0
        faster = faster or (down and ram[at.PENDING_TEMPO] > ram[at.TEMPO])
        beats.append((frames, down, faster))
        frames += BEAT_LADDER[ram[at.PENDING_TEMPO]] if down or faster else ram[at.BEAT_LENGTH]
    return beats


def draw_marker(offset: int, down: bool, faster: bool) -> None:
    height = 7 if down else 5
    color = ORANGE if faster else (GOLD if down else BONE)
    width = 3 if down else 2
    for side in (-1, 1):
        x = CENTER + side * offset
        pyxel.rect(x - width // 2, MIDDLE - height, width, height * 2, color)


def draw_target(ram: Memory) -> None:
    flash = ram[at.BEAT_PHASE] < FLASH_FRAMES
    pyxel.circ(CENTER, MIDDLE, 8, GOLD if flash else DUSK)
    pyxel.circb(CENTER, MIDDLE, 8, BONE)
    pyxel.circ(CENTER, MIDDLE - 2, 2, INK)
    pyxel.tri(CENTER, MIDDLE - 1, CENTER - 2, MIDDLE + 4, CENTER + 2, MIDDLE + 4, INK)
    if flash:
        pyxel.circb(CENTER, MIDDLE, 10 + ram[at.BEAT_PHASE] * 2, GOLD)


def draw_window() -> None:
    early = round(EARLY_WINDOW * PIXELS_PER_FRAME)
    faded(0.6)
    pyxel.rect(CENTER - early, MIDDLE - 9, early * 2 + 1, 18, SLATE)
    solid()


def draw_grade(ram: Memory) -> None:
    if not ram[at.GRADE_TIMER] or ram[at.GRADE] not in GRADES:
        return
    text, color = GRADES[ram[at.GRADE]]
    write_shadowed(FONT, CENTER - text_width(text, 1) // 2, GRADE_Y, text, (color, INK), 1)


def draw_side_panels(ram: Memory) -> None:
    write(FONT, 6, TRACK_TOP + 5, "STREAK", FOG, 1)
    write(FONT, 6, TRACK_TOP + 14, f"x{word(ram, at.STREAK)}", GOLD, 1)
    tempo = f"{bpm(ram[at.TEMPO])} BPM"
    write(FONT, SCREEN_WIDTH - 6 - text_width(tempo, 1), TRACK_TOP + 5, tempo, BONE, 1)
    write(FONT, SCREEN_WIDTH - 66, TRACK_TOP + 14, "DASH", FOG, 1)
    ready = DASH_COOLDOWN - ram[at.DASH_WAIT]
    for pip in range(DASH_COOLDOWN):
        color = CYAN if not ram[at.DASH_WAIT] else (SLATE if pip < ready else NIGHT)
        pyxel.rect(SCREEN_WIDTH - 38 + pip * (PIP_WIDTH + 2), TRACK_TOP + 14, PIP_WIDTH, 6, color)


def draw_track(ram: Memory) -> None:
    pyxel.rect(0, TRACK_TOP, SCREEN_WIDTH, 24, INK)
    pyxel.line(0, TRACK_TOP, SCREEN_WIDTH, TRACK_TOP, THEMES[stage_heist(ram)].accent)
    pyxel.line(CENTER - REACH, MIDDLE, CENTER + REACH, MIDDLE, NIGHT)
    if ram[at.MODE] == PLAY:
        draw_window()
    for frames, down, faster in upcoming(ram):
        offset = round(frames * PIXELS_PER_FRAME)
        if offset <= REACH:
            draw_marker(offset, down, faster)
    draw_target(ram)
    draw_side_panels(ram)
    draw_grade(ram)
