from bisect import bisect_right

import pyxel

from retrospeedlab.games.hushbeat.cast import HERO, PROP, blit, notes
from retrospeedlab.games.hushbeat.palette import GOLD, INK, NIGHT, ORANGE, SLATE
from retrospeedlab.games.hushbeat.sheet import FONT
from retrospeedlab.games.hushbeat.themes import THEMES
from retrospeedlab.games.shared.font import text_width, write_shadowed

SHOT_FRAMES = 180
SQUARE = 32
ROWS_BOTTOM = (112, 144, 176)
WALL_TOP = 64
INTERVALS = (30, 20, 10)
TAKES = (2, 4)
LOOT = (("Watch", 2), ("Gold", 4))
PATROL_FIRST, PATROL_SPAN = 3, 3
TRACK_Y, TRACK_PULL = 191, 3
STEP_FRAMES = 6
TEMPI = ("100 BPM", "120 BPM", "150 BPM")
TEMPO_Y = 24


def beat_frames() -> tuple[int, ...]:
    frames: list[int] = []
    clock, beat = 0, 0
    while clock < SHOT_FRAMES:
        frames.append(clock)
        clock += INTERVALS[sum(beat >= take for take in TAKES)]
        beat += 1
    return tuple(frames)


BEATS = beat_frames()


def room() -> None:
    theme = THEMES[0]
    pyxel.cls(INK)
    pyxel.rect(0, WALL_TOP, pyxel.width, ROWS_BOTTOM[0] - SQUARE - WALL_TOP, theme.wall_face[0])
    for x in range(2, pyxel.width, 4):
        pyxel.line(x, WALL_TOP + 2, x, ROWS_BOTTOM[0] - SQUARE - 3, theme.wall_face[1])
    pyxel.line(0, WALL_TOP, pyxel.width, WALL_TOP, theme.trim)
    for x in range(16, pyxel.width, 64):
        blit("Shelf", x, ROWS_BOTTOM[0] - SQUARE, False, PROP)
    for row, bottom in enumerate(ROWS_BOTTOM):
        for column in range(pyxel.width // SQUARE):
            color = theme.floor[(row + column) % 2]
            pyxel.rect(column * SQUARE, bottom - SQUARE, SQUARE, SQUARE, color)


def track(clock: int, since: int) -> None:
    pyxel.line(0, TRACK_Y, pyxel.width, TRACK_Y, NIGHT)
    for frame in BEATS:
        reach = (frame - clock) * TRACK_PULL
        if 0 < reach < pyxel.width // 2:
            for x in (pyxel.width // 2 - reach, pyxel.width // 2 + reach):
                pyxel.line(x, TRACK_Y - 4, x, TRACK_Y + 4, ORANGE)
    pyxel.circb(pyxel.width // 2, TRACK_Y, 6 + (2 if since < 4 else 0), GOLD if since < 4 else SLATE)


def quickening(clock: int) -> None:
    beat = bisect_right(BEATS, clock) - 1
    since = clock - BEATS[beat]
    room()
    for (name, column), take in zip(LOOT, TAKES, strict=True):
        x = column * SQUARE + SQUARE // 2
        taken = BEATS[take] + STEP_FRAMES
        if clock < taken:
            blit(name, x, ROWS_BOTTOM[2] - 8, False, PROP)
        else:
            notes(x, ROWS_BOTTOM[2] - 16, clock - taken, (5, 5), 0)
    lap, step = divmod(beat, PATROL_SPAN)
    column = PATROL_FIRST + (step if lap % 2 == 0 else PATROL_SPAN - step)
    stepping = since < STEP_FRAMES
    guard_x = column * SQUARE + SQUARE // 2
    blit("Guard side step" if stepping else "Guard side", guard_x, ROWS_BOTTOM[1], lap % 2 == 1, HERO)
    slide = min(since, STEP_FRAMES) * SQUARE // STEP_FRAMES
    x = max(0, beat - 1) * SQUARE + (slide if beat else 0) + SQUARE // 2
    blit("Juno side step" if stepping and beat else "Juno side", x, ROWS_BOTTOM[2], False, HERO)
    track(clock, since)
    tempo = TEMPI[sum(clock >= BEATS[take] + STEP_FRAMES for take in TAKES)]
    write_shadowed(FONT, (pyxel.width - text_width(tempo, 2)) // 2, TEMPO_Y, tempo, (ORANGE, NIGHT), 2)
