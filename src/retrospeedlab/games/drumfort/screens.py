import pyxel

from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.backdrop import draw_gate, scatter
from retrospeedlab.games.drumfort.cast import DEFENDERS
from retrospeedlab.games.drumfort.drumview import NAMES
from retrospeedlab.games.drumfort.endless import cleared, current_stage, endless
from retrospeedlab.games.drumfort.palette import (
    BRASS,
    BRONZE,
    CREAM,
    GOLD,
    INK,
    MAROON,
    NIGHT,
    ORANGE,
    PLUM,
    RUST,
    SKY,
    STEEL,
)
from retrospeedlab.games.drumfort.sheet import FONT
from retrospeedlab.games.drumfort.sprites import animation, blit, blit_foot
from retrospeedlab.games.drumfort.stages import STAGES
from retrospeedlab.games.drumfort.themes import TITLE_THEME
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write_centered, write_shadowed
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

SHADOW = (CREAM, NIGHT)
DEMO_PERIOD = 240
DEMO_LANES = 3
DEMO_TOP, DEMO_LANE = 112, 26
DEMO_LEFT, DEMO_RIGHT = 56, 200
DEMO_TURN = 70
DEMO_SLIDE = 12
DEMO_ROWS = (("Winder 1", "Corker 1", "Corker 1"), ("Winder 1", "Bulwark 1", ""), ("Corker 1", "Sparker 1", ""))
BAND_TOP, BAND_HEIGHT = 84, 64
SPLIT_TOP, SPLIT_STEP = 96, 11
STARS = 40
STAR_FLOOR = 140
MOON_X, MOON_Y = 236, 22
TILE = 16
GROUND_TOP, GROUND_ROWS = 178, 1
PARADE = 6
PARADE_GAP = 48
PARADE_NAMES = ("Nibbler", "Scuttler", "Nibbler", "Helmbug", "Skipper", "Brute")
PLAQUE_LEFT, PLAQUE_TOP, PLAQUE_WIDTH, PLAQUE_HEIGHT = 72, LOGO_Y, 112, 27
NUMBER = 4
HOOK = "THE GUNS STAY PUT. THE KEEP TURNS."
TITLE_INK = TitleInk(CREAM, NIGHT, GOLD)
PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT = 24, 6, 208, 226


def demo_rows_y(clock: int) -> list[int]:
    shift = 0 if clock < DEMO_TURN else min(DEMO_SLIDE, clock - DEMO_TURN) * DEMO_LANE // DEMO_SLIDE
    return [DEMO_TOP + ((index * DEMO_LANE + shift) % (DEMO_LANES * DEMO_LANE)) for index in range(DEMO_LANES)]


def draw_demo_rows(clock: int, frame: int) -> None:
    pyxel.clip(DEMO_LEFT, DEMO_TOP - DEMO_LANE, DEMO_RIGHT - DEMO_LEFT, DEMO_LANES * DEMO_LANE)
    for row, foot in zip(DEMO_ROWS, demo_rows_y(clock)):
        pyxel.line(DEMO_LEFT, foot + 1, DEMO_RIGHT, foot + 1, BRASS)
        for column, name in enumerate(row):
            if name:
                blit_foot(name, DEMO_LEFT + 14 + column * 22, foot)
    pyxel.clip()


def draw_demo(frame: int) -> None:
    clock = frame % DEMO_PERIOD
    pyxel.rect(DEMO_LEFT - 4, DEMO_TOP - DEMO_LANE - 2, DEMO_RIGHT - DEMO_LEFT + 8, DEMO_LANES * DEMO_LANE + 4, NIGHT)
    pyxel.rectb(DEMO_LEFT - 4, DEMO_TOP - DEMO_LANE - 2, DEMO_RIGHT - DEMO_LEFT + 8, DEMO_LANES * DEMO_LANE + 4, BRONZE)
    draw_demo_rows(clock, frame)
    target = DEMO_TOP + DEMO_LANE
    walker_x = DEMO_RIGHT - 8 - clock // 4
    if clock < DEMO_TURN + 60:
        blit_foot(f"Nibbler {animation(frame, 2)}", walker_x, target)
    if DEMO_TURN + DEMO_SLIDE < clock < DEMO_TURN + 60:
        pyxel.circ(DEMO_LEFT + 30 + (clock - DEMO_TURN) * 3 % 80, target - 12, 1, ORANGE)
    elif DEMO_TURN + 60 <= clock < DEMO_TURN + 78:
        blit(f"Boom {min(3, (clock - DEMO_TURN - 60) // 6 + 1)}", walker_x, target - 8)
    blit(f"Gear {animation(frame, 2) if DEMO_TURN <= clock < DEMO_TURN + DEMO_SLIDE else 1}", DEMO_LEFT - 14, DEMO_TOP)


def draw_night(frame: int) -> None:
    pyxel.cls(NIGHT)
    for star in range(STARS):
        if (frame // 10 + star) % 7:
            pyxel.pset(scatter(star, 21) % 256, scatter(star, 22) % STAR_FLOOR, CREAM if star % 3 else SKY)
    pyxel.circ(MOON_X, MOON_Y, 9, CREAM)
    pyxel.circ(MOON_X + 3, MOON_Y - 2, 2, STEEL)
    pyxel.circ(MOON_X - 3, MOON_Y + 3, 1, STEEL)


def draw_parade(frame: int) -> None:
    for column in range(0, 256, TILE):
        for row in range(GROUND_ROWS):
            colour = TITLE_THEME.ground[(column // TILE + row) % 2]
            pyxel.rect(column, GROUND_TOP + row * TILE, TILE, TILE, colour)
    pyxel.line(0, GROUND_TOP, 255, GROUND_TOP, BRASS)
    for index in range(PARADE):
        x = (index * PARADE_GAP - frame // 2) % (256 + PARADE_GAP) - 16
        blit_foot(f"{PARADE_NAMES[index % len(PARADE_NAMES)]} {animation(frame + index * 3, 2)}", x, GROUND_TOP + 14)
    blit_foot(f"Pim {animation(frame, 2)}", 14, GROUND_TOP + 16)


def draw_plaque(frame: int) -> None:
    pyxel.rect(PLAQUE_LEFT, PLAQUE_TOP, PLAQUE_WIDTH, PLAQUE_HEIGHT, BRONZE)
    pyxel.rectb(PLAQUE_LEFT, PLAQUE_TOP, PLAQUE_WIDTH, PLAQUE_HEIGHT, GOLD)
    pyxel.rectb(PLAQUE_LEFT + 2, PLAQUE_TOP + 2, PLAQUE_WIDTH - 4, PLAQUE_HEIGHT - 4, BRASS)
    blit(f"Gear {animation(frame, 2)}", PLAQUE_LEFT - 8, PLAQUE_TOP + PLAQUE_HEIGHT // 2)
    blit(f"Gear {3 - animation(frame, 2)}", PLAQUE_LEFT + PLAQUE_WIDTH + 8, PLAQUE_TOP + PLAQUE_HEIGHT // 2)
    write_centered(FONT, PLAQUE_TOP + 6, "DRUMFORT", (GOLD, MAROON), 2)


def draw_title(ram: bytes) -> None:
    frame = ram[at.FRAME]
    draw_night(frame)
    draw_plaque(frame)
    draw_demo(frame)
    draw_parade(frame)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCK]), frame, TITLE_INK)


def draw_band(colour: int) -> None:
    pyxel.rect(0, BAND_TOP, 256, BAND_HEIGHT, INK)
    pyxel.line(0, BAND_TOP, 255, BAND_TOP, colour)
    pyxel.line(0, BAND_TOP + BAND_HEIGHT - 1, 255, BAND_TOP + BAND_HEIGHT - 1, colour)


def draw_new_cards(level: int) -> None:
    cards = STAGES[level].cards
    fresh = [kind for kind in cards if level == 0 or kind not in STAGES[level - 1].cards]
    left = 128 - len(fresh) * 13
    for index, kind in enumerate(fresh):
        blit_foot(f"{NAMES[kind]} 1", left + 13 + index * 26, BAND_TOP + BAND_HEIGHT - 4)
        if index == len(fresh) - 1 and level:
            write_shadowed(FONT, left + 28 + index * 26, BAND_TOP + BAND_HEIGHT - 12, "NEW!", (GOLD, INK), 1)
    if fresh and not level:
        names = " ".join(f"{NAMES[kind].upper()} {DEFENDERS[kind].cost}" for kind in fresh)
        write_centered(FONT, BAND_TOP + BAND_HEIGHT + 4, names, SHADOW, 1)


def draw_endless_intro(ram: bytes) -> None:
    stage = current_stage(ram)
    draw_band(ORANGE)
    write_centered(FONT, BAND_TOP + 6, f"FIELD {cleared(ram) + 1}", (ORANGE, MAROON), 2)
    write_centered(FONT, BAND_TOP + 24, f"ENDLESS - {stage.name.upper()}", SHADOW, 1)
    write_centered(FONT, BAND_TOP + 34, stage.motto.upper(), (SKY, NIGHT), 1)
    write_centered(FONT, BAND_TOP + 46, f"SCORE {triple(ram, at.SCORE):07d}", (GOLD, NIGHT), 1)


def draw_intro(ram: bytes) -> None:
    if endless(ram):
        draw_endless_intro(ram)
        return
    level = ram[at.LEVEL]
    stage = STAGES[level]
    draw_band(GOLD)
    write_centered(FONT, BAND_TOP + 6, stage.name.upper(), (GOLD, MAROON), 2)
    write_centered(FONT, BAND_TOP + 24, f"FIELD {level + 1} OF {len(STAGES)}", SHADOW, 1)
    write_centered(FONT, BAND_TOP + 34, stage.motto.upper(), (SKY, NIGHT), 1)
    draw_new_cards(level)


def draw_clear(ram: bytes) -> None:
    draw_band(SKY)
    write_centered(FONT, BAND_TOP + 8, "FIELD CLEAR" if endless(ram) else "HELD", (GOLD, MAROON), 2)
    write_centered(
        FONT, BAND_TOP + 30, f"TIME {stopwatch(triple(ram, at.SPLITS + ram[at.LEVEL] * at.SPLIT_SIZE))}", SHADOW, 1
    )
    write_centered(FONT, BAND_TOP + 42, f"LOCKS {ram[at.LOCKS]}  KILLS {word(ram, at.KILLS)}", (SKY, NIGHT), 1)


def draw_defeated(ram: bytes) -> None:
    if ram[at.FRAME] % 20 < 14:
        write_centered(FONT, 100, "FERROX FALLS!", (GOLD, MAROON), 2)
        write_centered(FONT, 122, "THE RUST RECEDES", SHADOW, 1)


def draw_splits(ram: bytes) -> None:
    for index, stage in enumerate(STAGES):
        y = SPLIT_TOP + index * SPLIT_STEP
        split = stopwatch(triple(ram, at.SPLITS + index * at.SPLIT_SIZE))
        write_shadowed(FONT, 44, y, f"{index + 1} {stage.name.upper()}", (STEEL, NIGHT), 1)
        write_shadowed(FONT, 212 - text_width(split, 1), y, split, (GOLD, NIGHT), 1)


def draw_win(ram: bytes) -> None:
    frame = ram[at.FRAME]
    draw_night(frame)
    pyxel.rect(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, INK)
    pyxel.rectb(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, BRASS)
    write_centered(FONT, 14, "FERROX IS SCRAP", (GOLD, MAROON), 2)
    write_centered(FONT, 32, "PIM OILS THE DRUM. BEDTIME.", (BRASS, NIGHT), 1)
    write_centered(FONT, 46, "FINAL TIME", (STEEL, NIGHT), 1)
    write_centered(FONT, 58, stopwatch(triple(ram, at.TIMER)), (CREAM, PLUM), 2)
    draw_splits(ram)
    write_centered(FONT, 172, f"SCORE {triple(ram, at.SCORE):07d}", SHADOW, 1)
    stats = f"KILLS {word(ram, at.KILLS)}  SPINS {word(ram, at.SPINS)}  CALLS {ram[at.CALLS]}"
    write_centered(FONT, 186, stats, (SKY, NIGHT), 1)
    write_centered(FONT, 198, f"DRUM TURNS {word(ram, at.TURNS)}", (BRASS, NIGHT), 1)
    if not ram[at.MODE_TIMER] and frame % 40 < 28:
        write_centered(FONT, 220, "PRESS ENTER", SHADOW, 1)


def draw_game_over(ram: bytes) -> None:
    pyxel.cls(INK)
    draw_gate((True,) * 5, ram[at.FRAME], 1)
    write_centered(FONT, 96, "THE GATE FELL", (RUST, NIGHT), 2)
    if endless(ram):
        draw_endless_over(ram)
        return
    write_centered(FONT, 124, STAGES[ram[at.LEVEL]].name.upper(), SHADOW, 1)
    write_centered(FONT, 136, f"SCORE {triple(ram, at.SCORE):07d}", SHADOW, 1)


def draw_endless_over(ram: bytes) -> None:
    write_centered(FONT, 60, "ENDLESS", (ORANGE, MAROON), 2)
    write_centered(FONT, 124, f"FIELDS CLEARED {cleared(ram)}", (GOLD, MAROON), 1)
    write_centered(FONT, 136, f"SCORE {triple(ram, at.SCORE):07d}", SHADOW, 1)
    write_centered(FONT, 148, f"TIME {stopwatch(triple(ram, at.TIMER))}", (SKY, NIGHT), 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] % 40 < 28:
        write_centered(FONT, 164, "PRESS ENTER", SHADOW, 1)
